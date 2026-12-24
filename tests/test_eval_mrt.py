"""Seam: the app's table in, how it compares with OneMap out, with OneMap replaced by set answers."""

from datetime import date
from typing import Any

import pytest

from nettworth.eval_mrt import Comparison, compare, onemap_minutes, report
from nettworth.onemap import NoAnswer

DAY = date(2026, 12, 30)


def journey(*legs: tuple[str, str, str, int], waits: int = 0) -> dict[str, Any]:
    """Each leg is its kind, where it starts and ends, and its minutes."""
    return {
        "duration": (sum(minutes for *_, minutes in legs) + waits) * 60,
        "legs": [
            {
                "transitLeg": kind != "WALK",
                "from": {"name": start},
                "to": {"name": end},
                "duration": minutes * 60,
            }
            for kind, start, end, minutes in legs
        ],
    }


BEDOK, BUGIS = "BEDOK MRT STATION", "BUGIS MRT STATION"
DIRECT = journey(("SUBWAY", BEDOK, BUGIS, 18))


def test_waits_between_trains_count_but_walks_to_and_from_the_stations_do_not() -> None:
    whole = journey(
        ("WALK", "Origin", BEDOK, 2),
        ("SUBWAY", BEDOK, "EXPO MRT STATION", 9),
        ("WALK", "EXPO MRT STATION", "EXPO MRT STATION", 3),
        ("SUBWAY", "EXPO MRT STATION", BUGIS, 8),
        ("WALK", BUGIS, "Destination", 4),
        waits=5,
    )
    assert onemap_minutes([whole], "Bedok", "Bugis") == 9 + 3 + 8 + 5


def test_a_walk_to_a_train_at_another_station_is_part_of_the_journey() -> None:
    walks = [("WALK", "Origin", BEDOK, 7), ("SUBWAY", BEDOK, BUGIS, 18)]
    elsewhere = journey(*walks, ("WALK", BUGIS, "Destination", 4))
    assert onemap_minutes([elsewhere], "Bedok North", "Bugis") == 7 + 18
    assert onemap_minutes([elsewhere], "Bedok", "Rochor") == 18 + 4


def test_the_fastest_journey_that_uses_a_train_counts() -> None:
    on_foot = journey(("WALK", "Origin", "Destination", 5))
    slow = journey(("TRAM", BEDOK, BUGIS, 30))
    assert onemap_minutes([on_foot, slow, DIRECT], "Bedok", "Bugis") == 18
    assert onemap_minutes([on_foot], "Bedok", "Bugis") is None
    assert onemap_minutes([], "Bedok", "Bugis") is None


STATIONS = [{"name": name, "lat": 1.3, "lon": 103.8 + i / 100} for i, name in enumerate("ABCD")]
TABLE = {"stations": STATIONS, "minutes": [[0 if a == b else 15 for a in "ABCD"] for b in "ABCD"]}


def test_different_random_pairs_are_compared_and_ones_without_trains_are_replaced() -> None:
    def ask(service: str, question: dict[str, object]) -> Any:
        if question["start"] == "1.3,103.8":  # no trains leave A
            raise NoAnswer("404")
        return {"plan": {"itineraries": [DIRECT]}}

    found = compare(TABLE, ask, DAY, wait=3, count=6, seed=1)
    pairs = {(one.start, one.end) for one in found}
    assert len(pairs) == 6
    assert all(start not in (end, "A") for start, end in pairs)
    assert {(one.ours, one.onemap) for one in found} == {(15, 18 + 3)}
    assert found == compare(TABLE, ask, DAY, wait=3, count=6, seed=1)


@pytest.mark.parametrize(("far_off", "verdict"), [(10, "Passed"), (11, "Failed")])
def test_90_in_100_must_be_within_5_minutes(far_off: int, verdict: str) -> None:
    close = [Comparison("A", "B", 20, 25.0)] * (100 - far_off)
    text = report(close + [Comparison("C", "D", 20, 25.1)] * far_off, DAY)
    assert verdict in text
    assert f"{100 - far_off} of 100" in text
    assert "C to D" in text and "A to B" not in text
