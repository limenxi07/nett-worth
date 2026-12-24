"""Seams: mrt.yaml in, a network out; and the real, saved ride times in, the app's table out."""

import gzip
import json
import time
from pathlib import Path

import pytest

from nettworth.mrt_by_hand import SetTime, load_set_times, rides_by_hand
from nettworth.mrt_router import Network, travel_minutes
from nettworth.mrt_table import (
    BY_HAND,
    NETWORK,
    OUTPUT,
    TIMES,
    TRANSFERS,
    all_rides,
    load_network,
    table,
)
from nettworth.mrt_times import Times, load_times

SETTINGS = """
wait_minutes: 3
wait_minutes_on: {{{waits}}}
longest_walk_minutes: 12
stop_seconds: 30
lines:
  Red: [R1 one-north, R2 Marina Bay]
  Blue: [B1 Marina Bay, B2 Bayfront]
"""


RIDES = {"R1-R2": 120, "R2-R1": 120, "B1-B2": 60, "B2-B1": 60}


WALK = "- {between: [R2, B1], seconds: 360, back: 300}"
WHERE = Times(dict.fromkeys(["R1", "R2", "B1", "B2"], (1.3, 103.8)), RIDES, {})


def loaded(folder: Path, waits: str = "", walks: str = WALK) -> Network:
    path, transfers = folder / "mrt.yaml", folder / "mrt_transfers.yaml"
    path.write_text(SETTINGS.format(waits=waits))
    transfers.write_text(walks)
    return load_network(path, transfers)


def test_the_network_and_its_settings_are_read_from_the_file(tmp_path: Path) -> None:
    network = loaded(tmp_path, "Blue: 5.5")
    assert [stop.name for stop in network.lines["Red"]] == ["one-north", "Marina Bay"]
    names, minutes = travel_minutes(network, {**RIDES, "B1-B2": 90}, {})
    assert minutes[names.index("one-north")][names.index("Bayfront")] == (3 + 2) + (6 + 5.5 + 1.5)


def test_each_direction_of_a_transfer_is_read_and_the_owners_answer_wins(tmp_path: Path) -> None:
    assert loaded(tmp_path).transfer_seconds == {("R2", "B1"): 360, ("B1", "R2"): 300}
    answered = WALK.replace("}", ", answer: {seconds: 60, back: 60}}")
    assert set(loaded(tmp_path, walks=answered).transfer_seconds.values()) == {60}


def test_a_wait_for_something_not_on_the_network_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Green"):
        loaded(tmp_path, "Green: 5")


def test_every_transfer_needs_a_walk_and_no_others_can_have_one(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="needs a walk between.*B1"):
        table(loaded(tmp_path, walks=""), WHERE, {})
    with pytest.raises(ValueError, match="R1.*where no lines meet"):
        table(loaded(tmp_path, walks=f"{WALK}\n- {{between: [R1, B2], seconds: 9}}"), WHERE, {})


def test_a_ride_time_set_by_hand_wins_and_must_be_on_a_line(tmp_path: Path) -> None:
    network, times = loaded(tmp_path), Times({}, RIDES, {})
    assert all_rides(network, times, rides_by_hand([SetTime(("R1", "R2"), 90, 80)])) == {
        **RIDES,
        "R1-R2": 90,
        "R2-R1": 80,
    }
    with pytest.raises(ValueError, match="R1-B2"):
        all_rides(network, times, {"R1-B2": 90})
    with pytest.raises(ValueError, match="B1-B2.*make stations"):
        all_rides(network, Times({}, {}, {}), {"R1-R2": 90})


@pytest.fixture(scope="module")
def real() -> str:
    network = load_network(NETWORK, TRANSFERS)
    by_hand = rides_by_hand(load_set_times(BY_HAND))
    times = load_times(TIMES)
    started = time.perf_counter()
    text = table(network, times, by_hand)
    assert time.perf_counter() - started < 5
    return text


def test_the_app_has_the_latest_table(real: str) -> None:
    assert OUTPUT.read_text() == real, "Run `make stations`"


def test_the_table_is_under_100_kb_when_downloaded(real: str) -> None:
    assert len(gzip.compress(real.encode())) < 100_000


def test_every_station_can_reach_every_other_in_whole_minutes(real: str) -> None:
    data = json.loads(real)
    count = len(data["stations"])
    assert count > 180
    assert len({station["name"] for station in data["stations"]}) == count
    for start, row in enumerate(data["minutes"]):
        assert len(row) == count
        for end, minutes in enumerate(row):
            assert isinstance(minutes, int)
            assert (minutes == 0) == (start == end)
            assert minutes < 120


def test_every_station_is_in_singapore(real: str) -> None:
    for station in json.loads(real)["stations"]:
        assert 1.2 < station["lat"] < 1.5 and 103.6 < station["lon"] < 104.1


@pytest.mark.parametrize(
    ("start", "end", "minutes"),
    [
        # Trains from Dhoby Ghaut do not go to Bayfront: change at Promenade. OneMap's trains and
        # change take 9 to 10 minutes, and the first wait is 3.
        ("Bras Basah", "Marina Bay", 13),
        # Trains go round the Bukit Panjang loop, not across it: 7.5 minutes, and a wait of 3.
        ("Petir", "Senja", 11),
    ],
)
def test_trains_run_only_where_they_really_do(
    real: str, start: str, end: str, minutes: int
) -> None:
    data = json.loads(real)
    names = [station["name"] for station in data["stations"]]
    assert abs(data["minutes"][names.index(start)][names.index(end)] - minutes) <= 1
