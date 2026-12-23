"""Seam: a place's main category, counted reviews and menu in, its categories out (spec 6.12)."""

from decimal import Decimal

import pytest

from nettworth.categories import find_categories
from nettworth.menus import Dish, DishType, Kind
from nettworth.review_topics import Category


def dishes(kind: Kind, *names: str) -> list[Dish]:
    price = Decimal(5)
    return [Dish(name, DishType.OTHER, (kind,), price, price, None) for name in names]


FIVE = ("One", "Two", "Three", "Four", "Five")


@pytest.mark.parametrize(
    ("main", "expected"),
    [
        ("Coffee shop", [Category.COFFEE]),
        ("Espresso bar", [Category.COFFEE]),
        ("Dessert shop", [Category.DESSERTS]),
        ("Ice cream shop", [Category.DESSERTS]),
        ("Patisserie", [Category.DESSERTS]),
        ("Japanese sweets restaurant", [Category.DESSERTS]),
        ("Cocktail bar", [Category.DRINKS]),
        ("Pub", [Category.DRINKS]),
        ("Matcha cafe", [Category.MATCHA]),
        ("Cafe", []),
        ("Bakery", []),  # bread is not a dessert
        ("Bubble tea store", []),  # not alcohol
        ("Bar & grill", []),
        ("Oyster bar restaurant", []),
        ("Pancake restaurant", []),  # contains "cake"
        ("Rice shop", []),  # contains "ice"
    ],
)
def test_googles_main_category_can_name_it(main: str, expected: list[Category]) -> None:
    assert find_categories([main], [], []) == expected


def test_googles_other_categories_do_not_count() -> None:
    assert find_categories(["Italian restaurant", "Cocktail bar"], [], []) == []


def test_three_reviewers_must_mention_it() -> None:
    assert find_categories(["Cafe"], [(Category.MATCHA,)] * 2, []) == []
    assert find_categories(["Cafe"], [(Category.MATCHA,)] * 3, []) == [Category.MATCHA]


def test_the_menu_must_have_five_items_of_that_kind() -> None:
    assert find_categories(["Cafe"], [], dishes(Kind.DESSERT, *FIVE[:4])) == []
    assert find_categories(["Cafe"], [], dishes(Kind.DESSERT, *FIVE)) == [Category.DESSERTS]
    assert find_categories(["Cafe"], [], dishes(Kind.ALCOHOL, *FIVE)) == [Category.DRINKS]


def test_one_item_in_several_sizes_counts_once() -> None:
    sizes = [f"Latte ({size})" for size in ("Small", "Medium", "Large")]
    menu = dishes(Kind.COFFEE, *sizes, "Mocha (Small)", "Mocha (Large)")
    assert find_categories(["Cafe"], [], menu) == []


def test_the_three_rules_are_not_added_together() -> None:
    reviews, menu = [(Category.COFFEE,)] * 2, dishes(Kind.COFFEE, *FIVE[:4])
    assert find_categories(["Cafe"], reviews, menu) == []


def test_a_place_can_have_several_in_a_fixed_order() -> None:
    reviews = [(Category.DESSERTS, Category.MATCHA)] * 3
    expected = [Category.COFFEE, Category.MATCHA, Category.DESSERTS]
    assert find_categories(["Coffee shop"], reviews, []) == expected


def test_a_place_with_no_google_category_has_none() -> None:
    assert find_categories([], [], []) == []
