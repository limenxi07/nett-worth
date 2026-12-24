"""Seams: mrt.yaml in, a network out; and the real, saved ride times in, the app's table out."""

import gzip
import json
import time
from pathlib import Path

import pytest

from nettworth.mrt_router import travel_minutes
from nettworth.mrt_table import NETWORK, OUTPUT, TIMES, load_network, table
from nettworth.mrt_times import load_times

SETTINGS = """
wait_minutes: 3
transfer_minutes: 4
transfer_minutes_at: {{{at}}}
stop_seconds: 30
rides_by_hand: {{{by_hand}}}
lines:
  Red: [R1 one-north, R2 Marina Bay]
  Blue: [B1 Marina Bay, B2 Bayfront]
"""


def written(folder: Path, at: str = "", by_hand: str = "") -> Path:
    path = folder / "mrt.yaml"
    path.write_text(SETTINGS.format(at=at, by_hand=by_hand))
    return path


def test_the_network_and_its_settings_are_read_from_the_file(tmp_path: Path) -> None:
    network, by_hand = load_network(written(tmp_path, "Marina Bay: 6", "R1-R2: 120"))
    assert [stop.name for stop in network.lines["Red"]] == ["one-north", "Marina Bay"]
    assert by_hand == {"R1-R2": 120}
    names, minutes = travel_minutes(network, {**by_hand, "B1-B2": 60})
    assert minutes[names.index("one-north")][names.index("Bayfront")] == (3 + 2) + (6 + 3 + 1)


@pytest.mark.parametrize(("at", "by_hand"), [("Marina Bya: 6", ""), ("", "R1-R3: 120")])
def test_a_setting_for_something_not_on_the_network_is_an_error(
    tmp_path: Path, at: str, by_hand: str
) -> None:
    with pytest.raises(ValueError, match="Marina Bya|R1-R3"):
        load_network(written(tmp_path, at, by_hand))


@pytest.fixture(scope="module")
def real() -> str:
    network, by_hand = load_network(NETWORK)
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
            assert minutes == data["minutes"][end][start]
            assert (minutes == 0) == (start == end)
            assert minutes < 120


def test_every_station_is_in_singapore(real: str) -> None:
    for station in json.loads(real)["stations"]:
        assert 1.2 < station["lat"] < 1.5 and 103.6 < station["lon"] < 104.1
