"""The menu rules: which photos are used, and what each dish costs nett (spec 6.5).

The AI only copies what each photo shows: dishes, printed prices and any note about charges.
Everything else is decided here, by rules that can be explained.
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from difflib import SequenceMatcher
from enum import StrEnum
from pathlib import Path

import yaml

from nettworth.place_type import PlaceType

FEWEST_ITEMS = 3  # a photo needs this many priced items to be the main menu photo
# How similar two names must be, from 0 to 1, to be one name spelled differently. The evaluation
# uses this too, so changing it changes those scores.
ALIKE = 0.8
DAYS_APART = 90  # other photos are used if posted within this many days of the main one
MOST_ON_PROMOTION = 10  # a longer list is a menu, even if the AI calls it a promotion
PROMOTION_DAYS = 90  # a promotion is used if its photo was posted this recently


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
    ADDED = "added"  # both are added to the printed prices, as in "++"
    SERVICE = "service"  # only service charge is added
    GST = "gst"  # only GST is added
    NOTHING = "nothing"


class Charges(StrEnum):
    """Which rule gave the nett prices, in the words the app shows."""

    NETT = "Nett on menu"
    ADDED = "Charges added"
    SERVICE_ADDED = "Service charge added"
    GST_ADDED = "GST added"
    ASSUMED_NETT = "Assumed nett"
    ESTIMATED = "Charges estimated"


@dataclass(frozen=True)
class Rates:
    service_charge: Decimal  # 0.10 means 10%
    gst: Decimal


def load_rates(path: Path) -> Rates:
    percent = yaml.safe_load(path.read_text())
    return Rates(
        service_charge=Decimal(percent["service_charge_percent"]) / 100,
        gst=Decimal(percent["gst_percent"]) / 100,
    )


@dataclass(frozen=True)
class PricedItem:
    name: str
    type: DishType
    kinds: tuple[Kind, ...]
    price: Decimal  # as printed
    description: str | None = None  # in the AI's own words, if the menu describes the dish


@dataclass(frozen=True)
class PhotoReading:
    """What the AI read in one photo or website page. Most photos show no menu, so have no items."""

    items: tuple[PricedItem, ...]
    stated: Stated
    service_percent: Decimal | None  # only if the photo gives a figure
    promotion: bool = False  # it shows a promotion or special, not the usual menu


@dataclass(frozen=True)
class Dish:
    name: str
    type: DishType
    kinds: tuple[Kind, ...]
    printed: Decimal  # internal: never shown or published
    nett: Decimal
    nett_without_charges: Decimal | None  # internal. Kept only when `nett` is an estimate
    description: str | None = None


@dataclass(frozen=True)
class Promotion:
    dish: Dish
    posted: str | None  # when its photo was posted, or its website page last changed


@dataclass(frozen=True)
class Menu:
    dishes: tuple[Dish, ...]
    charges: Charges
    photo_posted: str | None  # date of the main photo. None means "Photo date unknown"
    website: str | None  # set if the menu came from the place's own website, not from photos
    promotions: tuple[Promotion, ...] = ()  # from recent photos. Only used beside a website menu


# One dish in one photo or page: which photo or page, and the dish.
_Found = tuple[PhotoReading, PricedItem]
DatedReading = tuple[str | None, PhotoReading]  # when it was posted or last changed, if known


def build_menu(
    photos: Iterable[tuple[str | None, PhotoReading]], place_type: PlaceType, rates: Rates
) -> Menu | None:
    """Combine a place's photos, given as (date posted, reading). None means "No menu found"."""
    posted, readings = _choose_photos(list(photos))
    return _combine(readings, posted, None, place_type, rates) if readings else None


def build_online_menu(
    pages: Iterable[DatedReading], website: str, place_type: PlaceType, rates: Rates
) -> Menu | None:
    """Combine the pages of a place's website, leaving out promotions and old versions."""
    usual = _without_old_versions([page for page in pages if not _is_promotion(page[1])])
    if all(len(page.items) < FEWEST_ITEMS for page in usual):
        return None
    return _combine(usual, None, website, place_type, rates)


def _is_promotion(reading: PhotoReading) -> bool:
    """The AI once called a whole menu a promotion, because its first page advertised one."""
    return reading.promotion and len(reading.items) <= MOST_ON_PROMOTION


def _without_old_versions(pages: list[DatedReading]) -> list[PhotoReading]:
    """The pages, newest first, so that the newest price is used for a dish on several of them.

    Websites sometimes still link last year's menu. A page is an old version if a page at least 90
    days newer has half of its dishes or more. Pages with no date go last, and are kept.
    """
    pages = sorted(pages, key=lambda page: page[0] or "", reverse=True)
    kept: list[DatedReading] = []
    for updated, reading in pages:
        replaced = any(
            updated
            and newer
            and _days_between(updated, newer) >= DAYS_APART
            and _shared(reading, other) * 2 >= len(reading.items) > 0
            for newer, other in kept
        )
        if not replaced:
            kept.append((updated, reading))
    return [reading for _, reading in kept]


def _shared(reading: PhotoReading, other: PhotoReading) -> int:
    """How many of the first page's dishes are also on the other, by name."""
    return sum(
        any(alike(item.name, theirs.name) >= ALIKE for theirs in other.items)
        for item in reading.items
    )


def add_promotions(
    menu: Menu,
    pages: Sequence[DatedReading],
    photos: Iterable[DatedReading],
    place_type: PlaceType,
    rates: Rates,
    today: date,
) -> Menu:
    """Add dishes on a promotion, from the website or recent photos, that the menu does not have.

    Photos of the usual menu are ignored, because the website is the restaurant's own copy and
    easier to read. A promotion's own note about charges is used if it has one, and the menu's if
    not.
    """
    now = today.isoformat()
    # An undated photo could be years old, but an undated page is on the website today.
    found = [*pages, *(photo for photo in photos if photo[0])]
    recent = [
        (posted, reading)
        for posted, reading in found
        if _is_promotion(reading) and (not posted or _days_between(posted, now) <= PROMOTION_DAYS)
    ]

    def on_menu(item: PricedItem) -> bool:
        return any(
            same_dish(dish.name) == same_dish(item.name)
            or (dish.printed == item.price and alike(dish.name, item.name) >= ALIKE)
            for dish in menu.dishes
        )

    promotions: dict[tuple[str, ...], Promotion] = {}
    for posted, reading in sorted(recent, key=lambda one: one[0] or "", reverse=True):
        multiplier, charges = _charges(
            [reading, *(page for _, page in pages)], place_type, rates
        )
        for item in reading.items:
            if not on_menu(item):
                promotion = Promotion(_dish(item, multiplier, charges), posted)
                promotions.setdefault(same_dish(item.name), promotion)
    return replace(menu, promotions=tuple(promotions.values()))


def _combine(
    readings: Sequence[PhotoReading],
    posted: str | None,
    website: str | None,
    place_type: PlaceType,
    rates: Rates,
) -> Menu:
    found: dict[tuple[str, ...], list[_Found]] = {}
    for reading in readings:  # newest first
        for item in reading.items:
            found.setdefault(same_dish(item.name), []).append((reading, item))

    outvoted = _outvoted(found.values())
    items = []
    for same in found.values():
        # A website's newest page is its latest word, but a photo may be blurred or far away.
        item = same[0][1] if website else _most_agreed(same, outvoted)
        described = (one.description for _, one in same if one.description)
        items.append(replace(item, description=item.description or next(described, None)))

    multiplier, charges = _charges(readings, place_type, rates)
    return Menu(
        dishes=tuple(_dish(item, multiplier, charges) for item in items),
        charges=charges,
        photo_posted=posted,
        website=website,
    )


def _outvoted(dishes: Iterable[Sequence[_Found]]) -> Counter[int]:
    """How many of each photo's prices lose to one that more photos show, by the photo's id()."""
    lost: Counter[int] = Counter()
    for same in dishes:
        votes = Counter(item.price for _, item in same)
        most = max(votes.values())
        lost.update(id(photo) for photo, item in same if votes[item.price] < most)
    return lost


def _most_agreed(same: Sequence[_Found], outvoted: Mapping[int, int]) -> PricedItem:
    """The price most photos give. If tied, trust the photo with the smallest share of its prices
    outvoted, then the one showing the most prices, which is usually the closest, and then the
    newest."""
    votes = Counter(item.price for _, item in same)

    def trust(one: _Found) -> tuple[int, float, int]:
        photo, item = one
        shown = len(photo.items)
        return votes[item.price], -outvoted[id(photo)] / shown, shown

    return max(same, key=trust)[1]  # the first, so the newest, if still tied


def _dish(item: PricedItem, multiplier: Decimal, charges: Charges) -> Dish:
    return Dish(
        name=item.name,
        type=item.type,
        kinds=item.kinds,
        printed=item.price,
        nett=to_cent(item.price * multiplier),
        nett_without_charges=item.price if charges is Charges.ESTIMATED else None,
        description=item.description,
    )


def join_repeats(menu: Menu, use: Mapping[str, str]) -> Menu:
    """List a dish once if it goes by two names. `use` gives the name to use for each repeat.

    Names are joined only if the price is the same, so a wrong join never hides a price.
    """
    prices = {dish.name: dish.printed for dish in menu.dishes}
    dishes: dict[str, Dish] = {}
    for dish in menu.dishes:
        name = use.get(dish.name, dish.name)
        if prices.get(name) != dish.printed:
            name = dish.name
        kept = dishes.setdefault(name, replace(dish, name=name))
        if dish.description and not kept.description:
            dishes[name] = replace(kept, description=dish.description)
    return replace(menu, dishes=tuple(dishes.values()))


def with_charges(menu: Menu, charges: Charges, rates: Rates) -> Menu:
    """The menu with every nett price worked out again by another rule, at the usual rates.

    A promotion may have its own note about charges. It follows the menu only if its price was
    worked out with the same charges.
    """
    multiplier = _multiplier(charges, rates)
    dearest = max(menu.dishes, key=lambda dish: dish.printed)  # the least affected by rounding
    before = dearest.nett / dearest.printed if dearest.printed else Decimal(1)

    def again(dish: Dish) -> Dish:
        return replace(
            dish,
            nett=to_cent(dish.printed * multiplier),
            nett_without_charges=dish.printed if charges is Charges.ESTIMATED else None,
        )

    def follows(dish: Dish) -> bool:
        return abs(dish.nett - dish.printed * before) <= Decimal("0.01")

    return replace(
        menu,
        charges=charges,
        dishes=tuple(again(dish) for dish in menu.dishes),
        promotions=tuple(
            replace(one, dish=again(one.dish)) if follows(one.dish) else one
            for one in menu.promotions
        ),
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
    readings: Sequence[PhotoReading], place_type: PlaceType, rates: Rates
) -> tuple[Decimal, Charges]:
    """What to multiply printed prices by, and the rule used.

    One page often states the charges for the whole menu, so the newest statement on any of the
    photos or pages applies to every dish.
    """
    for reading in readings:
        if reading.stated is Stated.NETT:
            return _multiplier(Charges.NETT, rates), Charges.NETT
        # A food place may show prices before GST only if it says so (IRAS). So where a menu says
        # that only service charge is extra, GST is already included or not charged at all.
        if reading.stated is Stated.GST:
            return _multiplier(Charges.GST_ADDED, rates), Charges.GST_ADDED
        if reading.stated is not Stated.NOTHING:
            # "++" does not say how much service is, but another page may.
            percents = (r.service_percent for r in [reading, *readings])
            percent = next((p for p in percents if p is not None), None)
            if percent is not None:
                rates = replace(rates, service_charge=percent / 100)
            only_service = reading.stated is Stated.SERVICE
            charges = Charges.SERVICE_ADDED if only_service else Charges.ADDED
            return _multiplier(charges, rates), charges
    charges = unstated_charges(place_type)
    return _multiplier(charges, rates), charges


def unstated_charges(place_type: PlaceType) -> Charges:
    """The rule for a menu that does not mention charges."""
    if place_type is PlaceType.HAWKER:
        return Charges.ASSUMED_NETT
    # Unclear, so show the higher price: the bill should never be a nasty surprise.
    return Charges.ESTIMATED


def _multiplier(charges: Charges, rates: Rates) -> Decimal:
    """What to multiply printed prices by under this rule."""
    if charges in (Charges.NETT, Charges.ASSUMED_NETT):
        return Decimal(1)
    if charges is Charges.SERVICE_ADDED:
        return 1 + rates.service_charge
    if charges is Charges.GST_ADDED:
        return 1 + rates.gst
    # GST is charged on the service charge too, so 10% and 9% make 1.199, not 1.19.
    return (1 + rates.service_charge) * (1 + rates.gst)


def same_dish(name: str) -> tuple[str, ...]:
    """A key that is equal for two names with the same words, in any order.

    One photo of a menu may give "1kg Roasted Pork" and another "Roasted Pork (1kg)". A "/" counts
    as a word, because "Char Siew/Pork" is a choice of one and "Char Siew + Pork" is both.
    """
    return tuple(sorted(re.findall(r"\w+|/", name.casefold())))


def alike(one: str, other: str) -> float:
    """How similar two names are, from 0 to 1. Spaces are ignored, because "Soya Beancurd" is also
    written "Soyabean Curd"."""
    one, other = one.casefold().replace(" ", ""), other.casefold().replace(" ", "")
    return SequenceMatcher(None, one, other, autojunk=False).ratio()


def _days_between(first: str, second: str) -> int:
    return abs((date.fromisoformat(first) - date.fromisoformat(second)).days)
