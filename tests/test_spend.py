"""Seam 14: typical spend and its fallbacks (spec 6.6)."""

from dataclasses import replace
from decimal import Decimal

import pytest

from nettworth.menus import Charges, Dish, DishType, Kind, Menu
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
    google: str = "",
    place: PlaceType = PlaceType.RESTAURANT,
) -> Spend | None:
    menu = Menu(tuple(d for group in groups for d in group), Charges.NETT, "2026-12-01", None)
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
    estimates = [replace(dish, nett_without_charges=dish.printed) for dish in MAINS]
    estimated, known = spend(estimates), spend(MAINS)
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


def named(kind: DishType, *items: tuple[str, str]) -> list[Dish]:
    return [Dish(name, kind, (), Decimal(p), Decimal(p), None) for name, p in items]


def alcohol(*prices: str) -> list[Dish]:
    return [replace(dish, kinds=(Kind.ALCOHOL,)) for dish in dishes(DishType.DRINK, *prices)]


@pytest.mark.parametrize("place", [PlaceType.RESTAURANT, PlaceType.CAFE, PlaceType.HAWKER])
def test_alcohol_counts_only_at_a_bar(place: PlaceType) -> None:
    assert exact(spend(alcohol("12", "14", "19"), place=PlaceType.BAR)) == ("30.00", Source.MENU)
    assert spend(alcohol("12", "14", "19"), place=place) is None


def test_a_restaurants_average_drink_leaves_out_alcohol() -> None:
    assert exact(spend(MAINS, DRINKS, alcohol("22", "30"))) == ("22.33", Source.MENU)
    assert exact(spend(MAINS, alcohol("22", "30"))) == ("17.33", Source.MENU_NO_DRINKS)


def test_a_dish_in_several_sizes_counts_once_at_its_smallest() -> None:
    mains = named(
        DishType.MAIN,
        *(("Duck Rice (1)", "5"), ("Duck Rice (Size 2)", "8"), ("Duck Rice (Size 3)", "15")),
        *(("Pizza (6 Slices)", "46"), ("Pizza (4 Slices)", "29")),
        *(("Pork Rice (Small)", "6"), ("Pork Rice (Large)", "10"), ("PORK RICE (Middle)", "8")),
        ("Laksa", "8"),
    )
    assert exact(spend(mains, place=PlaceType.HAWKER)) == ("12.00", Source.MENU)  # 48 / 4


def test_one_main_in_three_sizes_is_enough_prices() -> None:
    mains = named(DishType.MAIN, ("Rice (S)", "5"), ("Rice (M)", "6"), ("Rice (L)", "9"))
    sides = named(DishType.SIDE, ("Egg", "1"))
    assert exact(spend(mains, sides, place=PlaceType.HAWKER)) == ("5.00", Source.MENU)


def test_versions_that_are_not_sizes_each_count() -> None:
    mains = named(DishType.MAIN, ("Wrap (Ala Carte)", "7"), ("Wrap (Set)", "9"), ("Bowl", "8"))
    assert exact(spend(mains, place=PlaceType.CAFE)) == ("8.00", Source.MENU)


def test_a_portion_for_several_people_counts_as_a_main_at_its_price_per_person() -> None:
    shared = named(
        DishType.OTHER,
        *(("Chicken (2 Pax)", "12"), ("Chicken (3 Pax)", "15")),  # $6 each for two
        ("Seafood Pasta (2 - 3 pax)", "80"),  # $40 each, using the smaller number of people
        ("Whole Chicken", "34"),  # does not say how many it serves, so it is left out
    )
    mains = named(DishType.MAIN, ("Laksa", "8"))
    assert exact(spend(shared, mains, place=PlaceType.HAWKER)) == ("18.00", Source.MENU)
