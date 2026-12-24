"""Gets each station's location and each ride's time from OneMap once, and saves them.

They are in mrt_times.json, which is committed, so building the table needs no internet or account.
"""

import json
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import date
from itertools import chain
from pathlib import Path

from nettworth.mrt_router import Network, Stop, ride_name
from nettworth.onemap import Ask, Point, search, train_journeys

AT_ONCE = 4  # questions to OneMap at the same time


@dataclass(frozen=True)
class Times:
    stations: dict[str, Point]  # where each code is, such as "EW5"
    rides: dict[str, int]  # seconds between neighbouring stations, such as "EW5-EW6"


def load_times(path: Path) -> Times:
    if not path.exists():
        return Times({}, {})
    saved = json.loads(path.read_text())
    return Times({code: (lat, lon) for code, (lat, lon) in saved["stations"].items()}, saved["rides"])


def save_times(times: Times, path: Path) -> None:
    path.write_text(json.dumps(asdict(times), indent=1) + "\n")


def fetch_missing(
    network: Network, times: Times, ask: Ask, day: date, by_hand: Iterable[str] = ()
) -> list[str]:
    """Add to `times` whatever this network needs that is not saved yet.

    Returns the rides OneMap gave no usable time for.
    """
    stops = {stop.code: stop for stop in chain(*network.lines.values())}
    new_stops = [stop for code, stop in stops.items() if code not in times.stations]
    known = {*times.rides, *by_hand}
    new_rides = [ride for ride in network.rides if ride_name(*ride) not in known]

    def seconds(ride: tuple[Stop, Stop]) -> int | None:
        return train_seconds(ask, times.stations, *ride, day)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        # Results are kept as they arrive, so if OneMap fails, the next run carries on from there.
        for stop, point in zip(new_stops, pool.map(lambda stop: _locate(ask, stop), new_stops)):
            times.stations[stop.code] = point
        unusable = []
        for ride, found in zip(new_rides, pool.map(seconds, new_rides)):
            if found:
                times.rides[ride_name(*ride)] = found
            else:  # none, or 0 seconds, which cannot be right
                unusable.append(ride_name(*ride))
    return unusable


def _locate(ask: Ask, stop: Stop) -> Point:
    """OneMap lists stations as "CITY HALL MRT STATION (EW13 / NS25)"."""
    name = stop.name.upper()
    for words in (
        f"{name} STATION ({stop.code})",
        # Jurong East is listed only under the code of a line that is not open yet.
        f"{name} STATION",
    ):
        for place, point in search(ask, words):
            title, _, codes = place["SEARCHVAL"].partition(" (")
            right_code = stop.code in codes.rstrip(")").split(" / ") or stop.code not in words
            if title in (f"{name} MRT STATION", f"{name} LRT STATION") and right_code:
                return point
    raise ValueError(f"OneMap does not know {stop.name} ({stop.code}). Check mrt.yaml.")


def train_seconds(
    ask: Ask, where: dict[str, Point], start: Stop, end: Stop, day: date
) -> int | None:
    """How long OneMap's train takes between two stations on one line. None if it gives none."""
    for journey in train_journeys(ask, where[start.code], where[end.code], day):
        for leg in journey["legs"]:
            ends = (leg["from"].get("stopCode"), leg["to"].get("stopCode"))
            if leg["transitLeg"] and ends == (start.code, end.code):
                return int(leg["duration"])
    return None
