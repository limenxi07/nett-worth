"""Seam 1: listings in, chosen places out. Every listing here is invented."""

from pathlib import Path
from typing import Any

import pytest

from nettworth.areas import load_areas
from nettworth.listings import Listing
from nettworth.selection import find_candidates, pick_places, pick_trial_places

AREAS = load_areas(Path(__file__).parent.parent / "areas.yaml")
TELOK_AYER = {"lat": 1.28222, "lon": 103.84833}
AMOY = {"lat": 1.27935, "lon": 103.84670}


def listing(name: str = "Test Cafe", **changes: Any) -> Listing:
    values: dict[str, Any] = {
        "place_id": name,
        "name": name,
        "categories": ("Restaurant",),
        "review_count": 100,
        **TELOK_AYER,
    }
    return Listing(**{**values, **changes})


def stall(name: str = "Test Stall", **changes: Any) -> Listing:
    values: dict[str, Any] = {
        "categories": ("Hawker Stall",),
        "postal_code": "069111",
        "review_count": 20,
        **AMOY,
    }
    return listing(name, **{**values, **changes})


def qualifies(one: Listing) -> bool:
    return len(find_candidates([one], AREAS)) == 1


@pytest.mark.parametrize(("reviews", "expected"), [(99, False), (100, True)])
def test_a_restaurant_needs_100_reviews(reviews: int, expected: bool) -> None:
    assert qualifies(listing(review_count=reviews)) is expected


@pytest.mark.parametrize(("reviews", "expected"), [(19, False), (20, True)])
def test_a_stall_in_a_listed_hawker_centre_needs_20_reviews(reviews: int, expected: bool) -> None:
    assert qualifies(stall(review_count=reviews)) is expected


@pytest.mark.parametrize(
    "clues",
    [
        {"address": "7 Maxwell Rd, #01-25, Amoy Street Food Center, Singapore"},
        {"name": "Laksa @ Amoy Street Food Centre"},
        {"categories": ("Soup shop", "Hawker Stall")},
    ],
)
def test_a_stall_is_recognised_when_google_has_the_wrong_postal_code(clues: dict[str, Any]) -> None:
    assert qualifies(stall(**{"postal_code": "069907", "categories": ("Cafe",), **clues}))


def test_a_restaurant_beside_a_hawker_centre_is_not_a_stall() -> None:
    assert not qualifies(stall(categories=("Restaurant",), postal_code="069999"))


DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def test_a_business_google_marks_closed_is_left_out() -> None:
    assert not qualifies(listing(closed=True))
    assert not qualifies(stall(closed=True))


def test_a_business_closed_on_every_day_is_left_out() -> None:
    assert not qualifies(listing(hours={day: ["Closed"] for day in DAYS}))


def test_a_business_closed_on_some_days_is_kept() -> None:
    hours = {day: ["Closed"] for day in DAYS} | {"Monday": ["9 am–2:30 pm"]}
    assert qualifies(listing(hours=hours))


def test_a_business_with_unknown_hours_is_kept() -> None:
    assert qualifies(listing(hours={}))


def test_places_outside_the_area_are_left_out() -> None:
    assert not qualifies(listing(lat=1.3000, lon=103.8000))


@pytest.mark.parametrize(
    "category", ["Barber shop", "Hotel", "Gym", "Hawker center", "Food court", "Supermarket"]
)
def test_businesses_that_do_not_serve_meals_or_drinks_are_left_out(category: str) -> None:
    assert not qualifies(listing(categories=(category,)))


@pytest.mark.parametrize(
    "category", ["Ramen restaurant", "Coffee shop", "Bar", "Bakery", "Dessert shop", "Hawker Stall", "Grill", "Pie shop"]
)
def test_food_and_drink_businesses_are_kept(category: str) -> None:
    assert qualifies(listing(categories=(category,)))


def candidates(stalls: int, others: int) -> list[Any]:
    """Invented places. Review counts fall as the number in the name rises."""
    found = [stall(f"stall {i}", review_count=5000 - i) for i in range(stalls)]
    found += [listing(f"other {i}", review_count=9000 - i) for i in range(others)]
    return find_candidates(found, AREAS)


def counts(places: list[Any]) -> tuple[int, int]:
    stalls = sum(p.hawker_centre is not None for p in places)
    return stalls, len(places) - stalls


@pytest.mark.parametrize(
    ("found", "picked"),
    [
        ((100, 300), (60, 140)),  # plenty of both
        ((40, 300), (40, 160)),  # short of stalls, so others fill the gap
        ((100, 120), (80, 120)),  # short of others, so stalls fill the gap
        ((50, 100), (50, 100)),  # under the limit, so everything is kept
        ((150, 50), (150, 50)),  # exactly 200, so everything is kept
    ],
)
def test_picks_60_stalls_and_140_others(found: tuple[int, int], picked: tuple[int, int]) -> None:
    assert counts(pick_places(candidates(*found))) == picked


def test_picks_the_places_with_the_most_reviews() -> None:
    names = {p.listing.name for p in pick_places(candidates(100, 300))}
    assert {"stall 0", "stall 59", "other 0", "other 139"} <= names
    assert not {"stall 60", "other 140"} & names


def test_the_trial_has_8_stalls_and_12_others() -> None:
    trial = pick_trial_places(pick_places(candidates(100, 300)))
    assert counts(trial) == (8, 12)


def test_the_trial_covers_well_reviewed_and_thinly_reviewed_places() -> None:
    names = {p.listing.name for p in pick_trial_places(pick_places(candidates(100, 300)))}
    assert {"stall 0", "stall 59", "other 0", "other 139"} <= names


def test_the_trial_is_the_same_every_time() -> None:
    places = pick_places(candidates(100, 300))
    assert pick_trial_places(places) == pick_trial_places(list(reversed(places)))


def test_the_trial_refuses_to_run_short() -> None:
    with pytest.raises(ValueError, match="8 hawker stalls"):
        pick_trial_places(candidates(5, 300))
