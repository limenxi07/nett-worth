"""Seam: where places are in, their 2 nearest stations and walks out, with OneMap replaced."""

from pathlib import Path

import pytest

from nettworth.onemap import NoAnswer, OneMapError, Point
from nettworth.station_walks import StationWalkStore, fetch_walks, station_platforms

PLACE = (1.28, 103.85)
# An interchange has a location for each line. Far's is nearest by its second one.
STATIONS = {
    "Near": [(1.281, 103.85)],
    "Middle": [(1.284, 103.85)],
    "Far": [(1.30, 103.85), (1.2785, 103.85)],
}


class FakeOneMap:
    def __init__(self, seconds: dict[Point, int]) -> None:
        self.seconds = seconds
        self.asked: list[tuple[Point, Point]] = []

    def __call__(self, start: Point, end: Point) -> int:
        self.asked.append((start, end))
        if start not in self.seconds:
            raise NoAnswer("no way on foot")
        return self.seconds[start]


@pytest.fixture
def store(tmp_path: Path) -> StationWalkStore:
    return StationWalkStore(tmp_path / "test.sqlite")


def test_a_place_gets_its_2_nearest_stations_with_the_shorter_walk_first(
    store: StationWalkStore,
) -> None:
    onemap = FakeOneMap({(1.281, 103.85): 510, (1.2785, 103.85): 269})
    fetch_walks([PLACE], STATIONS, onemap, store)
    assert store.nearest(PLACE) == [
        {"name": "Far", "walking_minutes": 4},
        {"name": "Near", "walking_minutes": 9},  # half a minute rounds up, as in the travel table
    ]


def test_only_new_places_are_asked_about(store: StationWalkStore) -> None:
    onemap = FakeOneMap({(1.281, 103.85): 60, (1.2785, 103.85): 120})
    for _ in range(2):
        fetch_walks([PLACE, PLACE], STATIONS, onemap, store)
    assert len(onemap.asked) == 2


def test_a_new_station_nearby_is_asked_about(store: StationWalkStore) -> None:
    onemap = FakeOneMap({(1.281, 103.85): 60, (1.2785, 103.85): 120, PLACE: 30})
    fetch_walks([PLACE], STATIONS, onemap, store)
    fetch_walks([PLACE], {**STATIONS, "New": [PLACE]}, onemap, store)
    assert [one["name"] for one in store.nearest(PLACE) or []] == ["New", "Near"]


def test_a_place_with_no_way_on_foot_stays_unknown(store: StationWalkStore) -> None:
    fetch_walks([PLACE], STATIONS, FakeOneMap({}), store)
    assert store.nearest(PLACE) is None


def test_one_station_with_no_way_on_foot_does_not_lose_the_other(store: StationWalkStore) -> None:
    fetch_walks([PLACE], STATIONS, FakeOneMap({(1.281, 103.85): 60}), store)
    assert store.nearest(PLACE) == [{"name": "Near", "walking_minutes": 1}]


def test_walks_found_before_onemap_fails_are_kept(store: StationWalkStore) -> None:
    other = (1.2801, 103.85)
    onemap = FakeOneMap({(1.281, 103.85): 60, (1.2785, 103.85): 120})

    def fails_later(start: Point, end: Point) -> int:
        if end == other:
            raise OneMapError("OneMap is down")
        return onemap(start, end)

    with pytest.raises(OneMapError):
        fetch_walks([PLACE, other], STATIONS, fails_later, store)
    assert store.nearest(PLACE)


def test_every_station_in_the_travel_table_has_a_location() -> None:
    platforms = station_platforms()
    assert len(platforms) == 184
    assert len(platforms["Outram Park"]) == 3
