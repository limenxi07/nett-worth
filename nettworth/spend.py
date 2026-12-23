"""Typical spend: the nett cost of a typical meal, as one $10 band (spec 6.6).

At a restaurant that is the average main plus the average drink. Anywhere else it is the average
main alone, because people often order no drink there.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from statistics import mean

from nettworth.menus import Charges, Dish, DishType, Menu, to_cent
from nettworth.place_type import PlaceType

FEWEST_PRICES = 3  # an average of fewer prices than this says little
FOOD = {DishType.MAIN, DishType.SIDE, DishType.DESSERT}  # "Other" is add-ons and things to buy
# A "drink" printed at this much or more is a bottle or something to share. Wine lists are full of
# them, and one $700 bottle would swamp the average.
SHARED_DRINK = Decimal(40)
WARN_BEYOND = Decimal(5)  # dollars outside Google's range


class Source(StrEnum):
    MENU = "From menu"
    MENU_NO_DRINKS = "From menu, no drink prices"
    GOOGLE = "From Google, charges unknown"


@dataclass(frozen=True)
class Spend:
    band: str
    exact: Decimal  # internal: never shown or published
    source: Source
    estimated: bool  # the band is marked "est."
    may_have_changed: bool  # shows "Prices may have changed"


def typical_spend(
    menu: Menu | None, google_range: str, place_type: PlaceType
) -> Spend | None:
    """Use the menu if it has enough prices, then Google's range. None means "Unknown"."""
    google = _parse_range(google_range)
    with_drink = place_type is PlaceType.RESTAURANT
    if menu and (meal := _meal(menu.dishes, lambda dish: dish.nett, with_drink)):
        nett, source = meal
        printed = _meal(menu.dishes, lambda dish: dish.printed, with_drink)
        return _spend(
            nett,
            source,
            estimated=menu.charges is Charges.ESTIMATED,
            # Printed prices, because Google's range does not say whether charges are included.
            may_have_changed=bool(google and printed and _far_outside(printed[0], google)),
        )
    if google:
        return _spend((google[0] + google[1]) / 2, Source.GOOGLE)
    return None


def band(figure: Decimal) -> str:
    """The $10 band holding this figure. One on a boundary goes in the higher band."""
    if figure < 10:
        return "Under $10"
    if figure >= 100:
        return "$100+"
    lowest = int(figure // 10) * 10
    return f"${lowest}–{lowest + 10}"


def _meal(
    dishes: tuple[Dish, ...], price: Callable[[Dish], Decimal], with_drink: bool
) -> tuple[Decimal, Source] | None:
    """The cost of a typical meal using this price of each dish, or None if too few have one."""
    mains = [price(dish) for dish in dishes if dish.type is DishType.MAIN]
    food = [price(dish) for dish in dishes if dish.type in FOOD]
    drinks = [
        price(dish)
        for dish in dishes
        if dish.type is DishType.DRINK and dish.printed < SHARED_DRINK
    ]

    # Three mains are best. Otherwise any three foods, which covers cafes and dessert shops.
    eaten = mains if len(mains) >= FEWEST_PRICES else food
    if len(eaten) >= FEWEST_PRICES:
        if not with_drink:
            return mean(eaten), Source.MENU
        if drinks:
            return mean(eaten) + mean(drinks), Source.MENU
        return mean(eaten), Source.MENU_NO_DRINKS
    if not food and len(drinks) >= FEWEST_PRICES:  # a bar: two drinks stand in for a meal
        return 2 * mean(drinks), Source.MENU
    return None


def _spend(
    figure: Decimal, source: Source, estimated: bool = False, may_have_changed: bool = False
) -> Spend:
    exact = to_cent(figure)
    return Spend(band(exact), exact, source, estimated, may_have_changed)


def _parse_range(google_range: str) -> tuple[Decimal, Decimal] | None:
    """Read "$10–20". Anything else, such as "$$" or "$100+", has no middle to use."""
    match = re.fullmatch(r"\$(\d+)\s*[–-]\s*\$?(\d+)", google_range.strip())
    return (Decimal(match[1]), Decimal(match[2])) if match else None


def _far_outside(figure: Decimal, google: tuple[Decimal, Decimal]) -> bool:
    lowest, highest = google
    return figure < lowest - WARN_BEYOND or figure > highest + WARN_BEYOND
