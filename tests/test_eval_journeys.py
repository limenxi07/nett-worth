"""Seam: random pairs in, how the app compares with OneMap out, with both replaced by set answers."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from itertools import islice
from typing import Any

import pytest

from nettworth.eval_journeys import (
    SPREAD,
    AppJourney,
    Comparison,
    Pair,
    compare,
    fastest,
    random_pairs,
    report,
)
from nettworth.onemap import NoAnswer

DAY = date(2026, 12, 30)
NOON = datetime(2026, 12, 30, 4, tzinfo=UTC)  # 12:00 in Singapore
STATIONS = [{"name": "Bedok", "lat": 1.324, "lon": 103.93}, {"name": "Bugis", "lat": 1.3, "lon": 103.856}]
PLACES = [{"name": "Tian Tian", "lat": 1.28, "lon": 103.845}, {"name": "Bar", "lat": 1.279, "lon": 103.846}]


def journey(arrives: float, duration: int = 1, *rides: tuple[str, str]) -> dict[str, Any]:
    """One that arrives this many minutes after 12:00."""
    legs = [{"transitLeg": True, "mode": mode, "route": route} for mode, route in rides]
    return {
        "endTime": int((NOON + timedelta(minutes=arrives)).timestamp() * 1000),
        "duration": duration * 60,
        "legs": [{"transitLeg": False, "mode": "WALK", "route": ""}, *legs],
    }


def compared(app: int | None, onemap: float, name: str = "Tian Tian") -> Comparison:
    pair = Pair("Bedok", (1.32, 103.93), {**PLACES[0], "name": name})
    return Comparison(pair, AppJourney(app, "walk") if app is not None else None, onemap, "bus 2")


def test_time_is_counted_from_noon_until_the_first_to_arrive() -> None:
    late = journey(40, 25, ("BUS", "14"))
    early = journey(35.5, 30, ("BUS", "2"), ("SUBWAY", "EW"))
    assert fastest([late, early], DAY) == (35.5, "bus 2, train EW")  # not 25, its duration
    assert fastest([journey(9)], DAY) == (9, "walk")


def test_the_same_seed_gives_the_same_pairs_and_another_gives_others() -> None:
    pairs = list(islice(random_pairs(STATIONS, PLACES, 1), 50))
    assert pairs == list(islice(random_pairs(STATIONS, PLACES, 1), 50))
    assert pairs != list(islice(random_pairs(STATIONS, PLACES, 2), 50))
    assert {pair.place["name"] for pair in pairs} == {"Tian Tian", "Bar"}
    where = {station["name"]: (station["lat"], station["lon"]) for station in STATIONS}
    for pair in pairs:
        assert pair.start == pytest.approx(where[pair.station], abs=SPREAD + 0.00001)


def test_only_pairs_onemap_has_no_journey_for_are_replaced() -> None:
    asked: list[dict[str, object]] = []

    def ask(service: str, question: dict[str, object]) -> Any:
        asked.append(question)
        if len(asked) == 2:
            raise NoAnswer
        return {"plan": {"itineraries": [journey(30)]}}

    def ask_app(pairs: Sequence[Pair]) -> list[AppJourney | None]:
        return [None, *(AppJourney(33, "walk") for _ in pairs[1:])]

    pairs = list(islice(random_pairs(STATIONS, PLACES, 1), 4))
    found, replaced = compare(iter(pairs), ask, ask_app, DAY, count=3)
    assert replaced == 1
    assert [one.pair for one in found] == [pairs[0], pairs[2], pairs[3]]
    assert [one.difference for one in found] == [None, 3, 3]
    assert [one.close for one in found] == [False, True, True]  # no way in the app is a miss
    assert (asked[0]["mode"], asked[0]["time"]) == ("TRANSIT", "12:00:00")


@pytest.mark.parametrize(
    ("app", "close"), [(40, True), (20, True), (41, False), (19, False), (None, False)]
)
def test_within_10_minutes_either_way_is_close(app: int | None, close: bool) -> None:
    assert compared(app, 30).close is close


def test_80_of_100_passes_and_79_fails() -> None:
    good, bad = compared(30, 30), compared(50, 30)
    assert "**Passed:** 80 of 100" in report([good] * 80 + [bad] * 20, 0, 20, DAY)
    assert "**Failed:** 79 of 100" in report([good] * 79 + [bad] * 21, 0, 20, DAY)


def test_the_report_lists_the_worst_first_and_leaves_out_those_within_5_minutes() -> None:
    found = [compared(36, 30, "Near"), compared(33, 30, "Same"), compared(10, 30, "A | B"), compared(None, 30, "Lost")]
    text = report(found, 7, 20, DAY)
    rows = [line for line in text.splitlines() if line.startswith("| Bedok")]
    assert [row.split(" | ")[1] for row in rows] == ["Lost", "A / B", "Near"]
    assert "| None | 30 | |" in rows[0] and rows[0].endswith("Too far |")
    assert rows[1].endswith("| 10 | 30 | -20 | walk | bus 2 | Too far |")
    assert "7 were replaced" in text and "found no way for 1." in text
