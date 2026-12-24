"""Seam: a small network and saved times in, new times out, with OneMap replaced by set answers."""

from datetime import date
from pathlib import Path
from threading import Event
from typing import Any

import pytest

from nettworth.mrt_router import Network, Stop
from nettworth.mrt_times import Times, fetch_missing, load_times, save_times
from nettworth.onemap import NoAnswer, OneMapError, sign_in, train_journeys

DAY = date(2026, 12, 30)
BEDOK, TANAH_MERAH, SIMEI = Stop("EW5", "Bedok"), Stop("EW4", "Tanah Merah"), Stop("EW3", "Simei")
NETWORK = Network({"East West Line": (SIMEI, TANAH_MERAH, BEDOK)}, 30, 180, 720)
WHERE = {"Simei": (1.334, 103.950), "Tanah Merah": (1.327, 103.946), "Bedok": (1.324, 103.930)}


def ride(start: str, end: str, seconds: int) -> dict[str, Any]:
    return {
        "transitLeg": True,
        "duration": seconds,
        "from": {"stopCode": start},
        "to": {"stopCode": end},
    }


WALK = {"transitLeg": False, "duration": 60, "from": {}, "to": {}}


class FakeOneMap:
    """Answers searches from WHERE, and journeys with whatever legs a test sets."""

    def __init__(self, **legs: list[dict[str, Any]]) -> None:
        self.legs = legs
        self.asked: list[str] = []

    def __call__(self, service: str, question: dict[str, object]) -> Any:
        if service == "common/elastic/search":
            words = str(question["searchVal"])
            self.asked.append(words)
            return {"results": [self._found(stop) for stop in (BEDOK, TANAH_MERAH, SIMEI)]}
        ends = {f"{lat},{lon}": name for name, (lat, lon) in WHERE.items()}
        if question["routeType"] == "walk":
            self.asked.append("walk")
            return {"route_summary": {"total_time": 650}}
        journey = f"{ends[str(question['start'])]} to {ends[str(question['end'])]}"
        self.asked.append(journey)
        legs = self.legs.get(journey.replace(" ", "_"))
        if legs is None:
            raise NoAnswer("404")
        return {"plan": {"itineraries": [{"legs": legs}]}}

    def _found(self, stop: Stop) -> dict[str, str]:
        lat, lon = WHERE[stop.name]
        name = f"{stop.name.upper()} MRT STATION ({stop.code} / XX9)"
        return {"SEARCHVAL": name, "LATITUDE": str(lat), "LONGITUDE": str(lon)}


GOOD = {
    "Simei_to_Tanah_Merah": [WALK, ride("EW3", "EW4", 199), WALK],
    "Tanah_Merah_to_Bedok": [ride("EW4", "EW5", 149)],
    "Bedok_to_Tanah_Merah": [ride("EW5", "EW4", 210)],  # not the same as the other way
    "Tanah_Merah_to_Simei": [ride("EW4", "EW3", 199)],
}
RIDES = {"EW3-EW4": 199, "EW4-EW3": 199, "EW4-EW5": 149, "EW5-EW4": 210}


def test_every_ride_and_station_is_asked_for_once_and_kept(tmp_path: Path) -> None:
    onemap, times = FakeOneMap(**GOOD), Times({}, {}, {})
    assert fetch_missing(NETWORK, times, onemap, DAY, ()) == []
    assert times.rides == RIDES
    assert times.stations == {"EW3": WHERE["Simei"], "EW4": WHERE["Tanah Merah"], "EW5": WHERE["Bedok"]}
    assert times.walks == {"Simei": {"Tanah Merah": 650}}  # the only two under 1 km apart
    assert len(onemap.asked) == 8

    save_times(times, tmp_path / "times.json")
    again = load_times(tmp_path / "times.json")
    assert again == times
    onemap.asked.clear()
    assert fetch_missing(NETWORK, again, onemap, DAY, ()) == []
    assert onemap.asked == []


def test_a_ride_with_no_usable_time_is_reported_and_the_rest_are_kept() -> None:
    zero = {**GOOD, "Tanah_Merah_to_Bedok": [ride("EW4", "EW5", 0)]}
    past_it = {**GOOD, "Tanah_Merah_to_Bedok": [WALK, ride("EW3", "EW5", 400)]}
    no_route = {name: legs for name, legs in GOOD.items() if name != "Tanah_Merah_to_Bedok"}
    for answers in (zero, past_it, no_route):
        times = Times({}, {}, {})
        assert fetch_missing(NETWORK, times, FakeOneMap(**answers), DAY, ()) == ["EW4-EW5"]
        assert times.rides == {name: one for name, one in RIDES.items() if name != "EW4-EW5"}


def test_a_ride_set_by_hand_is_not_asked_for() -> None:
    onemap = FakeOneMap(**GOOD)
    assert fetch_missing(NETWORK, Times({}, {}, {}), onemap, DAY, {"EW4-EW5", "EW5-EW4"}) == []
    assert not {"Tanah Merah to Bedok", "Bedok to Tanah Merah"} & set(onemap.asked)


def test_two_stations_with_no_way_on_foot_do_not_stop_the_rest() -> None:
    def no_walks(service: str, question: dict[str, object]) -> Any:
        if question.get("routeType") == "walk":
            raise NoAnswer("404")
        return FakeOneMap(**GOOD)(service, question)

    times = Times({}, {}, {})
    assert fetch_missing(NETWORK, times, no_walks, DAY, ()) == []
    assert (times.rides, times.walks) == (RIDES, {})


def test_a_station_onemap_lists_under_another_code_is_found_by_name() -> None:
    renamed = Network({"East West Line": (Stop("NS1", "Simei"), BEDOK)}, 30, 180, 720)
    times = Times({}, {"NS1-EW5": 100, "EW5-NS1": 100}, {})
    fetch_missing(renamed, times, FakeOneMap(), DAY, ())
    assert times.stations["NS1"] == WHERE["Simei"]


def test_whatever_was_answered_before_onemap_failed_is_kept() -> None:
    onemap, second_asked = FakeOneMap(**GOOD), Event()

    def failing(service: str, question: dict[str, object]) -> Any:
        if question.get("start") == "1.334,103.95":  # the first ride, from Simei
            assert second_asked.wait(timeout=10)
            raise OneMapError("too busy")
        if "start" in question:
            second_asked.set()
        return onemap(service, question)

    times = Times({}, {}, {})
    with pytest.raises(OneMapError):
        fetch_missing(NETWORK, times, failing, DAY, ())
    assert len(times.stations) == 3
    assert "EW4-EW5" in times.rides and "EW3-EW4" not in times.rides


def test_an_answer_that_is_not_about_trains_is_an_error_not_no_train() -> None:
    with pytest.raises(OneMapError, match="maintenance"):
        train_journeys(lambda *asked: {"error": "maintenance"}, (1.3, 103.8), (1.4, 103.9), DAY)


def test_a_refused_password_is_tried_once() -> None:
    """Trying a wrong one again and again could lock the account."""
    tried: list[str] = []

    def send(address: str, body: dict[str, str] | None, headers: dict[str, str]) -> Any:
        tried.append(address)
        return {}

    ask = sign_in("me@example.com", "wrong", send)
    for _ in range(3):
        with pytest.raises(OneMapError, match="ONEMAP_EMAIL"):
            ask("anything", {})
    assert len(tried) == 1
