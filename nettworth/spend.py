"""Typical spend: the nett cost of a typical meal, as one $10 band (spec 6.6).

At a restaurant that is the average main plus the average drink. Anywhere else it is the average
main alone, because people often order no drink there. Every price is for one person: a dish in
several sizes counts once, at its smallest, and "2 pax" portions are divided by two.
"""

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from statistics import mean

from nettworth.menus import Dish, DishType, Kind, Menu, same_dish, to_cent
from nettworth.place_type import PlaceType

FEWEST_PRICES = 3  # an average of fewer prices than this says little
FOOD = {DishType.MAIN, DishType.SIDE, DishType.DESSERT}  # "Other" is add-ons and things to buy
# A "drink" printed at this much or more is a bottle or something to share. Wine lists are full of
# them, and one $700 bottle would swamp the average.
SHARED_DRINK = Decimal(40)
PEOPLE = re.compile(r"(\d+)(\s*(-|–|to)\s*\d+)?\s*(pax|persons?|people)\b", re.I)
SIZE = re.compile(  # in brackets at the end of a name, as the AI is told to write sizes
    r"\(\s*((extra )?(small|medium|middle|regular|large|big)( plate)?|[sml]|xl|(size )?\d+"
    r"|\d+ ?(slices?|pcs?|pieces?|g|cm|inch))\s*\)$",
    re.I,
)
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
    if menu and (meal := _meal(menu.dishes, lambda dish: dish.nett, place_type)):
        nett, source = meal
        printed = _meal(menu.dishes, lambda dish: dish.printed, place_type)
        return _spend(
            nett,
            source,
            estimated=any(dish.nett_without_charges is not None for dish in menu.dishes),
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
    dishes: Sequence[Dish], price: Callable[[Dish], Decimal], place_type: PlaceType
) -> tuple[Decimal, Source] | None:
    """The cost of a typical meal using this price of each dish, or None if too few have one."""
    mains = [dish for dish in dishes if _is_main(dish)]
    food = [dish for dish in dishes if _is_main(dish) or dish.type in FOOD]
    drinks = [
        price(dish)
        for dish in dishes
        if dish.type is DishType.DRINK
        and dish.printed < SHARED_DRINK
        # Away from bars, most people do not order alcohol, and it would push the figure up.
        and (place_type is PlaceType.BAR or Kind.ALCOHOL not in dish.kinds)
    ]

    # Three mains are best. Otherwise any three foods, which covers cafes and dessert shops.
    eaten = mains if len(mains) >= FEWEST_PRICES else food
    if len(eaten) >= FEWEST_PRICES:
        average = mean(_prices_for_one(eaten, price))
        if place_type is not PlaceType.RESTAURANT:
            return average, Source.MENU
        if drinks:
            return average + mean(drinks), Source.MENU
        return average, Source.MENU_NO_DRINKS
    if not food and len(drinks) >= FEWEST_PRICES:  # a bar: two drinks stand in for a meal
        return 2 * mean(drinks), Source.MENU
    return None


def _is_main(dish: Dish) -> bool:
    """Portions for several people are typed Other, but are mains once shared out."""
    return dish.type is DishType.MAIN or (dish.type is DishType.OTHER and _people(dish) > 1)


def _people(dish: Dish) -> int:
    """How many people a dish says it is for. "2-3 pax" gives 2, so the cost is not too low."""
    match = PEOPLE.search(dish.name)
    return max(1, int(match[1])) if match else 1


def _prices_for_one(dishes: Iterable[Dish], price: Callable[[Dish], Decimal]) -> list[Decimal]:
    """One price per person for each dish, from its smallest size."""
    smallest: dict[tuple[str, ...], Dish] = {}
    for dish in dishes:
        name = same_dish(SIZE.sub("", PEOPLE.sub("", dish.name).strip()))
        if name not in smallest or price(dish) < price(smallest[name]):
            smallest[name] = dish
    return [price(dish) / _people(dish) for dish in smallest.values()]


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
