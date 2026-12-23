"""Seam 14: typical spend and its fallbacks (spec 6.6)."""

from decimal import Decimal

import pytest

from nettworth.menus import Charges, Dish, DishType, Menu
from nettworth.place_type import PlaceType
from nettworth.spend import Source, Spend, band, typical_spend


def dishes(kind: DishType, *prices: str, times: str = "1") -> list[Dish]:
    """Dishes printed at `prices`, whose nett price is `times` as much."""
    return [
        Dish(f"{kind} {n}", kind, (), Decimal(p), Decimal(p) * Decimal(times), None)
        for n, p in enumerate(prices)
    ]


def spend(
    *groups: list[Dish],
    charges: Charges = Charges.NETT,
    google: str = "",
    place: PlaceType = PlaceType.RESTAURANT,
) -> Spend | None:
    menu = Menu(tuple(d for group in groups for d in group), charges, "2026-12-01", None)
    return typical_spend(menu, google, place)


def exact(result: Spend | None) -> tuple[str, Source]:
    assert result
    return f"{result.exact:.2f}", result.source


MAINS = dishes(DishType.MAIN, "10", "12", "30")
DRINKS = dishes(DishType.DRINK, "4", "6")


def test_at_a_restaurant_is_the_average_main_plus_the_average_drink() -> None:
    sides = dishes(DishType.SIDE, "1", "1", "1")
    assert exact(spend(MAINS, sides, DRINKS)) == ("22.33", Source.MENU)  # 52 / 3 + 5


@pytest.mark.parametrize("place", [PlaceType.HAWKER, PlaceType.CAFE, PlaceType.BAR])
def test_anywhere_else_is_the_average_main_alone(place: PlaceType) -> None:
    assert exact(spend(MAINS, DRINKS, place=place)) == ("17.33", Source.MENU)
    assert exact(spend(MAINS, place=place)) == ("17.33", Source.MENU)


def test_a_drink_printed_at_forty_dollars_or_more_is_a_bottle_and_is_left_out() -> None:
    drinks = dishes(DishType.DRINK, "4", "6", "40", "268", times="1.199")
    assert exact(spend(MAINS, drinks)) == ("23.33", Source.MENU)  # 52 / 3 + 5 x 1.199
    only_bottles = dishes(DishType.DRINK, "90", "120")
    assert exact(spend(MAINS, only_bottles)) == ("17.33", Source.MENU_NO_DRINKS)


def test_a_drink_just_under_forty_dollars_counts_even_if_charges_take_it_over() -> None:
    drinks = dishes(DishType.DRINK, "39.99", times="1.199")
    assert exact(spend(MAINS, drinks)) == ("65.28", Source.MENU)


def test_with_fewer_than_three_mains_uses_all_food() -> None:
    food = [
        *dishes(DishType.MAIN, "20", "10"), *dishes(DishType.SIDE, "6"),
        *dishes(DishType.DESSERT, "8"), *dishes(DishType.OTHER, "99"),
    ]  # fmt: skip
    assert exact(spend(food, DRINKS)) == ("16.00", Source.MENU)  # 44 / 4 + 5


@pytest.mark.parametrize("place", [PlaceType.BAR, PlaceType.RESTAURANT])
def test_with_no_food_prices_uses_two_average_drinks(place: PlaceType) -> None:
    drinks = dishes(DishType.DRINK, "12", "14", "19")
    assert exact(spend(drinks, place=place)) == ("30.00", Source.MENU)


@pytest.mark.parametrize("kind", [DishType.MAIN, DishType.DESSERT])
def test_restaurant_food_with_no_drink_prices_is_used_alone_and_says_so(kind: DishType) -> None:
    assert exact(spend(dishes(kind, "5", "7", "9"))) == ("7.00", Source.MENU_NO_DRINKS)


@pytest.mark.parametrize(
    "groups",
    [
        [dishes(DishType.MAIN, "5", "7"), dishes(DishType.DRINK, "2", "3", "4")],
        [dishes(DishType.DRINK, "2", "3")],
    ],
)
def test_too_few_prices_falls_back_to_google_then_unknown(groups: list[list[Dish]]) -> None:
    assert exact(spend(*groups, google="$20–30")) == ("25.00", Source.GOOGLE)
    assert spend(*groups) is None


def test_no_menu_uses_the_middle_of_googles_range() -> None:
    result = typical_spend(None, "$10–20", PlaceType.CAFE)
    assert exact(result) == ("15.00", Source.GOOGLE)
    assert result and not result.estimated and not result.may_have_changed
    assert exact(typical_spend(None, "$1-10", PlaceType.CAFE)) == ("5.50", Source.GOOGLE)


@pytest.mark.parametrize("unusable", ["", "$$", "$100+"])
def test_a_google_price_with_no_middle_is_unknown(unusable: str) -> None:
    assert typical_spend(None, unusable, PlaceType.CAFE) is None


@pytest.mark.parametrize(
    ("figure", "expected"),
    [
        ("0.50", "Under $10"), ("9.99", "Under $10"), ("10.00", "$10–20"), ("19.99", "$10–20"),
        ("20.00", "$20–30"), ("90.00", "$90–100"), ("99.99", "$90–100"), ("100.00", "$100+"),
        ("250.00", "$100+"),
    ],
)  # fmt: skip
def test_a_figure_on_a_boundary_goes_in_the_higher_band(figure: str, expected: str) -> None:
    assert band(Decimal(figure)) == expected


def test_the_figure_is_rounded_to_the_cent_before_choosing_the_band() -> None:
    result = spend(dishes(DishType.MAIN, "19.99", "19.99", "20.00", "20.00"))
    assert result and (str(result.exact), result.band) == ("20.00", "$20–30")


def test_the_band_is_estimated_if_the_prices_are() -> None:
    estimated = spend(MAINS, charges=Charges.ESTIMATED)
    known = spend(MAINS, charges=Charges.ADDED)
    assert estimated and estimated.estimated
    assert known and not known.estimated


@pytest.mark.parametrize(
    ("price", "changed"), [("4.99", True), ("5", False), ("25", False), ("25.01", True)]
)
def test_warns_when_the_printed_figure_is_over_five_dollars_outside_googles_range(
    price: str, changed: bool
) -> None:
    # The nett prices are double, which would wrongly warn at $25 if they were compared.
    result = spend(dishes(DishType.MAIN, price, price, price, times="2"), google="$10–20")
    assert result and result.may_have_changed is changed
