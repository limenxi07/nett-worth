"""Seam: the app's table in, how it compares with OneMap out, with OneMap replaced by set answers."""

from datetime import date
from typing import Any

import pytest

from nettworth.eval_mrt import Comparison, compare, onemap_minutes, report, route_minutes
from nettworth.mrt_router import Network, Stop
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


def answers(question_to_journeys: Any) -> Any:
    return lambda service, question: {"plan": {"itineraries": question_to_journeys(question)}}


def test_different_random_pairs_are_compared_and_ones_without_trains_are_replaced() -> None:
    def ask(service: str, question: dict[str, object]) -> Any:
        if question["start"] == "1.3,103.8":  # no trains leave A
            raise NoAnswer("404")
        return {"plan": {"itineraries": [DIRECT]}}

    found, replaced = compare(TABLE, ask, DAY, 3, lambda start, end: None, count=6, seed=1)
    assert replaced > 0
    pairs = {(one.start, one.end) for one in found}
    assert len(pairs) == 6
    assert all(start not in (end, "A") for start, end in pairs)
    assert {(one.ours, one.onemap) for one in found} == {(15, 18 + 3)}
    again = compare(TABLE, ask, DAY, 3, lambda start, end: None, count=6, seed=1)
    assert again == (found, replaced)


@pytest.mark.parametrize(
    ("onemap_train", "timed", "fastest"),
    [
        (17, None, 17 + 3),  # within 5 minutes, so there is no need to time the router's route
        (30, 14, 14),  # OneMap's own trains are faster on the router's route
        (30, 40, 30 + 3),  # they are not
        (5, None, 5 + 3),  # OneMap found a faster route, which the router missed
    ],
)
def test_the_routers_route_is_timed_only_if_it_is_much_faster(
    onemap_train: int, timed: int | None, fastest: float
) -> None:
    def time_route(start: str, end: str) -> float | None:
        assert timed is not None, "should not be asked"
        return timed

    ask = answers(lambda question: [journey(("SUBWAY", BEDOK, BUGIS, onemap_train))])
    [one], _ = compare(TABLE, ask, DAY, 3, time_route, count=1, seed=1)
    assert one.onemap == onemap_train + 3
    assert one.fastest == fastest


# Red runs A-W-X and Blue runs X-Y-D. The router's route changes at X. Its own ride, walk and wait
# times are set to something silly, to show that only OneMap's are used.
ROUTE = Network(
    {
        "Red": (Stop("R1", "A"), Stop("R2", "W"), Stop("R3", "X")),
        "Blue": (Stop("B1", "X"), Stop("B2", "Y"), Stop("B3", "D")),
    },
    stop_seconds=0,
    wait_seconds=180,
    transfer_seconds=6000,
)
RIDES = {"R1-R2": 1, "R2-R3": 1, "B1-B2": 1, "B2-B3": 1}
WHERE = {code: (float(i), 0.0) for i, code in enumerate(["R1", "R2", "R3", "B1", "B2", "B3"])}


def train(start: str, end: str, leaves: int, arrives: int) -> dict[str, Any]:
    return {
        "transitLeg": True,
        "from": {"stopCode": start},
        "to": {"stopCode": end},
        "startTime": leaves * 60_000,
        "endTime": arrives * 60_000,
        "duration": (arrives - leaves) * 60,
    }


def test_the_routers_route_is_timed_only_with_onemaps_trains_and_changes() -> None:
    walk = {"transitLeg": False, "duration": 120}
    legs = {
        ("0.0,0.0", "2.0,0.0"): [train("R1", "R3", 0, 9)],
        ("3.0,0.0", "5.0,0.0"): [train("B1", "B3", 0, 6)],
        # Around the change, from the stop before it to the stop after it: 5 minutes at X.
        ("1.0,0.0", "4.0,0.0"): [train("R2", "R3", 0, 4), walk, train("B1", "B2", 9, 12)],
    }

    def ask(service: str, question: dict[str, object]) -> Any:
        ends = (str(question["start"]), str(question["end"]))
        return {"plan": {"itineraries": [{"legs": legs[ends]}]}}

    assert route_minutes(ROUTE, RIDES, WHERE, ask, DAY, "A", "D") == 3 + 9 + 5 + 6

    legs["1.0,0.0", "4.0,0.0"] = [walk]  # OneMap does not change there
    assert route_minutes(ROUTE, RIDES, WHERE, ask, DAY, "A", "D") is None


@pytest.mark.parametrize(("far_off", "verdict"), [(10, "Passed"), (11, "Failed")])
def test_90_in_100_must_be_within_5_minutes_of_onemaps_fastest(far_off: int, verdict: str) -> None:
    close = [Comparison("A", "B", 20, 25.0)] * (97 - far_off)
    settled = [Comparison("E", "F", 20, 30.0, 21.0)] * 3
    text = report(close + settled + [Comparison("C", "D", 20, 25.1)] * far_off, 2, DAY)
    assert f"**{verdict}:** {100 - far_off} of 100" in text
    assert f"{97 - far_off} of 100" in text  # against OneMap's own answers alone
    assert "C to D" in text and "E to F" in text and "A to B" not in text
