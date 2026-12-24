"""Gets each station's location, and each ride's and walk's time, from OneMap once, and saves them.

They are in mrt_times.json, which is committed, so OneMap is asked only about what is new.
"""

import json
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import date
from itertools import chain, combinations, product
from pathlib import Path

from nettworth.areas import distance_m
from nettworth.mrt_router import Network, Stop, back, ride_name
from nettworth.onemap import Ask, NoAnswer, Point, search, train_journeys, walking_seconds

AT_ONCE = 4  # questions to OneMap at the same time
NEARBY_M = 1000  # in a straight line. A walk is longer, so mrt.yaml limits it further


@dataclass(frozen=True)
class Times:
    stations: dict[str, Point]  # where each code is, such as "EW5"
    rides: dict[str, int]  # seconds between neighbouring stations, such as "EW5-EW6"
    # Seconds on foot from a station to others nearby, by name. Each pair is listed once.
    walks: dict[str, dict[str, int]]


def load_times(path: Path) -> Times:
    if not path.exists():
        return Times({}, {}, {})
    saved = json.loads(path.read_text())
    stations = {code: (lat, lon) for code, (lat, lon) in saved["stations"].items()}
    return Times(stations, saved["rides"], saved["walks"])


def save_times(times: Times, path: Path) -> None:
    path.write_text(json.dumps(asdict(times), indent=1) + "\n")


def fetch_missing(
    network: Network, times: Times, ask: Ask, day: date, by_hand: Iterable[str]
) -> list[str]:
    """Add to `times` whatever this network needs that is not saved yet.

    Returns the rides OneMap gave no usable time for.
    """
    stops = {stop.code: stop for stop in chain(*network.lines.values())}
    new_stops = [stop for code, stop in stops.items() if code not in times.stations]
    known = {*times.rides, *by_hand, *map(back, by_hand)}
    new_rides = [ride for ride in network.rides if ride_name(*ride) not in known]

    # Each answer is saved as it arrives, so if OneMap fails, the next run carries on from there.
    def add_station(stop: Stop) -> None:
        times.stations[stop.code] = _locate(ask, stop)

    def add_ride(ride: tuple[Stop, Stop]) -> None:
        seconds = train_seconds(ask, times.stations, *ride, day)
        if seconds:  # 0 cannot be right
            times.rides[ride_name(*ride)] = seconds

    def add_walk(walk: tuple[Stop, Stop]) -> None:
        a, b = walk
        try:
            seconds = walking_seconds(ask, times.stations[a.code], times.stations[b.code])
        except NoAnswer:
            return  # there is no way on foot
        times.walks.setdefault(a.name, {})[b.name] = seconds

    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(add_station, new_stops))
        list(pool.map(add_ride, new_rides))
        list(pool.map(add_walk, _new_walks(network, times)))
    return [name for name in (ride_name(*ride) for ride in new_rides) if name not in times.rides]


def _new_walks(network: Network, times: Times) -> list[tuple[Stop, Stop]]:
    """Stations under NEARBY_M apart whose walk is not saved."""
    names = dict.fromkeys(stop.name for stop in chain(*network.lines.values()))
    pairs = [
        closest_platforms(network, times, a, b)
        for a, b in combinations(names, 2)
        if b not in times.walks.get(a, {}) and a not in times.walks.get(b, {})
    ]
    return [pair for pair in pairs if _metres(times, pair) < NEARBY_M]


def closest_platforms(network: Network, times: Times, start: str, end: str) -> tuple[Stop, Stop]:
    """Where to walk between two stations, because an interchange has several locations."""
    stops = set(chain(*network.lines.values()))
    starts, ends = ([stop for stop in stops if stop.name == name] for name in (start, end))
    return min(product(starts, ends), key=lambda pair: (_metres(times, pair), pair[0].code))


def _metres(times: Times, pair: tuple[Stop, Stop]) -> float:
    a, b = (times.stations[stop.code] for stop in pair)
    return distance_m(*a, *b)


def is_station(title: str, name: str) -> bool:
    """Whether OneMap's title, such as "BEDOK MRT STATION", is for the station with this name."""
    return title in (f"{name.upper()} MRT STATION", f"{name.upper()} LRT STATION")


def _locate(ask: Ask, stop: Stop) -> Point:
    """OneMap lists stations as "CITY HALL MRT STATION (EW13 / NS25)"."""
    for place, point in search(ask, f"{stop.name} STATION ({stop.code})"):
        title, _, codes = place["SEARCHVAL"].partition(" (")
        if is_station(title, stop.name) and stop.code in codes.rstrip(")").split(" / "):
            return point
    # Jurong East is listed only under the code of a line that is not open yet, so try the name.
    for place, point in search(ask, f"{stop.name} STATION"):
        if is_station(place["SEARCHVAL"].partition(" (")[0], stop.name):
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
