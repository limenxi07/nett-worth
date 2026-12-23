"""Seam 12: place type, from a listing's Google categories (spec 6.12)."""

import pytest

from nettworth.listings import Listing
from nettworth.place_type import PlaceType, place_type


def listing(*categories: str, address: str = "1 Club St") -> Listing:
    return Listing("id", "Test Place", categories, 100, 1.28, 103.85, address=address)


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("Hawker Stall", PlaceType.HAWKER),
        ("Kopitiam", PlaceType.HAWKER),
        ("Bar", PlaceType.BAR),
        ("Cocktail bar", PlaceType.BAR),
        ("Pub", PlaceType.BAR),
        ("Gastropub", PlaceType.BAR),
        ("Cafe", PlaceType.CAFE),
        ("Café", PlaceType.CAFE),
        ("Coffee shop", PlaceType.CAFE),
        ("Tea house", PlaceType.CAFE),
        ("Bakery", PlaceType.CAFE),
        ("Patisserie", PlaceType.CAFE),
        ("Dessert shop", PlaceType.CAFE),
        ("Ice cream shop", PlaceType.CAFE),
        ("Italian restaurant", PlaceType.RESTAURANT),
        ("Izakaya restaurant", PlaceType.RESTAURANT),
        ("Steak house", PlaceType.RESTAURANT),
        ("Bar & grill", PlaceType.RESTAURANT),  # these three serve meals or snacks, not drinks
        ("Oyster bar restaurant", PlaceType.RESTAURANT),
        ("Salad bar", PlaceType.RESTAURANT),
        ("Espresso bar", PlaceType.CAFE),
    ],
)
def test_the_main_category_decides(category: str, expected: PlaceType) -> None:
    assert place_type(listing(category), hawker_centre=None) is expected


def test_only_the_main_category_makes_a_bar_or_cafe() -> None:
    fortuna = listing("Italian restaurant", "Cocktail bar", "Cafe")
    assert place_type(fortuna, hawker_centre=None) is PlaceType.RESTAURANT


def test_hawker_comes_first_so_a_bar_or_bakery_in_a_centre_is_hawker() -> None:
    assert place_type(listing("Bar"), hawker_centre="Maxwell Food Centre") is PlaceType.HAWKER
    assert place_type(listing("Bakery", "Hawker Stall"), hawker_centre=None) is PlaceType.HAWKER


@pytest.mark.parametrize("where", ["Test Food Court", "Test Hawker Centre", "ABC Kopitiam"])
def test_a_stall_in_any_food_court_or_kopitiam_is_hawker(where: str) -> None:
    stall = listing("Chinese restaurant", address=f"5 Test Rd, #01-02, {where}, Singapore")
    assert place_type(stall, hawker_centre=None) is PlaceType.HAWKER


def test_no_category_is_a_restaurant() -> None:
    assert place_type(listing(), hawker_centre=None) is PlaceType.RESTAURANT
