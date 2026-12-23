"""The menu rules: which photos are used, and what each dish costs nett (spec 6.5).

The AI only copies what each photo shows: dishes, printed prices and any note about charges.
Everything else is decided here, by rules that can be explained.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from nettworth.place_type import PlaceType

FEWEST_ITEMS = 3  # a photo needs this many priced items to be the main menu photo
DAYS_APART = 90  # other photos are used if posted within this many days of the main one


class DishType(StrEnum):
    MAIN = "Main"
    SIDE = "Side"
    DRINK = "Drink"
    DESSERT = "Dessert"
    OTHER = "Other"


class Kind(StrEnum):
    """Marks that decide a place's categories. A dish can have several, such as matcha ice cream."""

    COFFEE = "coffee"
    MATCHA = "matcha"
    DESSERT = "dessert"
    ALCOHOL = "alcohol"


class Stated(StrEnum):
    """What a photo says about service charge and GST."""

    NETT = "nett"
    ADDED = "added"  # they are added to the printed prices, as in "++"
    NOTHING = "nothing"


class Charges(StrEnum):
    """Which rule gave the nett prices, in the words the app shows."""

    NETT = "Nett on menu"
    ADDED = "Charges added"
    ASSUMED_NETT = "Assumed nett"
    ESTIMATED = "Charges estimated"


@dataclass(frozen=True)
class Rates:
    service_charge: Decimal  # 0.10 means 10%
    gst: Decimal


@dataclass(frozen=True)
class PricedItem:
    name: str
    type: DishType
    kinds: tuple[Kind, ...]
    price: Decimal  # as printed


@dataclass(frozen=True)
class PhotoReading:
    """What the AI read in one photo. Most photos show no menu, so they have no items."""

    items: tuple[PricedItem, ...]
    stated: Stated
    service_percent: Decimal | None  # only if the photo gives a figure


@dataclass(frozen=True)
class Dish:
    name: str
    type: DishType
    kinds: tuple[Kind, ...]
    printed: Decimal  # internal: never shown or published
    nett: Decimal
    nett_without_charges: Decimal | None  # internal. Kept only when `nett` is an estimate


@dataclass(frozen=True)
class Menu:
    dishes: tuple[Dish, ...]
    charges: Charges
    photo_posted: str | None  # date of the main photo. None means "Photo date unknown"
    website: str | None  # set if the menu came from the place's own website, not from photos


def build_menu(
    photos: Iterable[tuple[str | None, PhotoReading]], place_type: PlaceType, rates: Rates
) -> Menu | None:
    """Combine a place's photos, given as (date posted, reading). None means "No menu found"."""
    posted, readings = _choose_photos(list(photos))
    return _combine(readings, posted, None, place_type, rates) if readings else None


def build_online_menu(
    pages: Sequence[PhotoReading], website: str, place_type: PlaceType, rates: Rates
) -> Menu | None:
    """Combine the pages of a place's website. Used only if its photos give no menu."""
    if all(len(page.items) < FEWEST_ITEMS for page in pages):
        return None
    return _combine(pages, None, website, place_type, rates)


def _combine(
    readings: Sequence[PhotoReading],
    posted: str | None,
    website: str | None,
    place_type: PlaceType,
    rates: Rates,
) -> Menu:
    newest: dict[tuple[str, ...], PricedItem] = {}
    for reading in readings:  # newest first, so the first price seen for a dish is kept
        for item in reading.items:
            newest.setdefault(_same_dish(item.name), item)

    multiplier, charges = _charges(readings, place_type, rates)
    return Menu(
        dishes=tuple(
            Dish(
                name=item.name,
                type=item.type,
                kinds=item.kinds,
                printed=item.price,
                nett=to_cent(item.price * multiplier),
                nett_without_charges=item.price if charges is Charges.ESTIMATED else None,
            )
            for item in newest.values()
        ),
        charges=charges,
        photo_posted=posted,
        website=website,
    )


def to_cent(amount: Decimal) -> Decimal:
    """Round to the nearest cent, with halves rounded up: 11.445 gives 11.45."""
    return amount.quantize(Decimal("0.01"), ROUND_HALF_UP)


def _choose_photos(
    photos: list[tuple[str | None, PhotoReading]],
) -> tuple[str | None, list[PhotoReading]]:
    """The main photo's date, and the readings to use, newest first."""
    dated = sorted(
        ((posted, reading) for posted, reading in photos if posted),
        key=lambda photo: photo[0],
        reverse=True,
    )
    for main, reading in dated:
        if len(reading.items) >= FEWEST_ITEMS:
            return main, [r for posted, r in dated if _days_between(posted, main) <= DAYS_APART]

    undated = [reading for posted, reading in photos if not posted]
    if any(len(reading.items) >= FEWEST_ITEMS for reading in undated):
        return None, undated
    return None, []


def _charges(
    readings: Iterable[PhotoReading], place_type: PlaceType, rates: Rates
) -> tuple[Decimal, Charges]:
    """What to multiply printed prices by, and the rule used.

    One page often states the charges for the whole menu, so the newest statement on any of the
    photos applies to every dish.
    """
    for reading in readings:
        if reading.stated is Stated.NETT:
            return Decimal(1), Charges.NETT
        if reading.stated is Stated.ADDED:
            percent = reading.service_percent
            service = rates.service_charge if percent is None else percent / 100
            return _with_charges(service, rates.gst), Charges.ADDED
    if place_type is PlaceType.HAWKER:
        return Decimal(1), Charges.ASSUMED_NETT
    # Unclear, so show the higher price: the bill should never be a nasty surprise.
    return _with_charges(rates.service_charge, rates.gst), Charges.ESTIMATED


def _with_charges(service: Decimal, gst: Decimal) -> Decimal:
    """GST is charged on the service charge too, so 10% and 9% make 1.199, not 1.19."""
    return (1 + service) * (1 + gst)


def _same_dish(name: str) -> tuple[str, ...]:
    """A key that is equal for two names with the same words, in any order.

    One photo of a menu may give "1kg Roasted Pork" and another "Roasted Pork (1kg)".
    """
    return tuple(sorted(re.findall(r"\w+", name.casefold())))


def _days_between(first: str, second: str) -> int:
    return abs((date.fromisoformat(first) - date.fromisoformat(second)).days)
