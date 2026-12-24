"""Writes the station-to-station table the app looks travel times up in: `make stations`."""

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml

from nettworth.mrt_router import Network, Stop, ride_name, travel_minutes
from nettworth.mrt_times import Times, fetch_missing, load_times, save_times
from nettworth.onemap import OneMapError, sign_in

ROOT = Path(__file__).parent.parent
NETWORK = ROOT / "mrt.yaml"
TIMES = ROOT / "mrt_times.json"
OUTPUT = ROOT / "app/public/data/stations.json"


def main() -> None:
    network, by_hand = load_network(NETWORK)
    times = load_times(TIMES)
    ask = sign_in(os.environ.get("ONEMAP_EMAIL", ""), os.environ.get("ONEMAP_PASSWORD", ""))
    try:
        unusable = fetch_missing(network, times, ask, next_wednesday(date.today()), by_hand)
    except OneMapError as error:
        sys.exit(f"{error}\nRun `make stations` again to carry on.")
    finally:
        save_times(times, TIMES)
    if unusable:
        rides = ", ".join(unusable)
        sys.exit(f"OneMap has no usable time for {rides}. Set them in rides_by_hand in mrt.yaml.")
    OUTPUT.write_text(table(network, times, by_hand))
    print(f"Wrote {OUTPUT.relative_to(ROOT)}.")


def load_network(path: Path) -> tuple[Network, dict[str, int]]:
    """The network, and the ride times set by hand."""
    data = yaml.safe_load(path.read_text())
    network = Network(
        lines={
            line: tuple(Stop(*stop.split(" ", 1)) for stop in stops)
            for line, stops in data["lines"].items()
        },
        stop_seconds=data["stop_seconds"],
        wait_seconds=data["wait_minutes"] * 60,
        transfer_seconds=data["transfer_minutes"] * 60,
        transfer_seconds_at={
            name: minutes * 60 for name, minutes in data["transfer_minutes_at"].items()
        },
        transfer_seconds_between={
            (name, frozenset({line, other})): minutes * 60
            for name, line, other, minutes in data["transfer_minutes_between"]
        },
    )
    by_hand: dict[str, int] = data["rides_by_hand"]
    platforms = {(line, stop.name) for line, stops in network.lines.items() for stop in stops}
    names = {name for _, name in platforms}
    rides = {ride_name(*ride) for ride in network.rides}
    between = {(line, name) for name, lines in network.transfer_seconds_between for line in lines}
    unknown = [
        *(network.transfer_seconds_at.keys() - names),
        *(between - platforms),
        *(by_hand.keys() - rides),
    ]
    if unknown:
        raise ValueError(f"{path.name} has settings for {unknown}, which are not on any line.")
    return network, by_hand


def table(network: Network, times: Times, by_hand: dict[str, int]) -> str:
    """Every station and where it is, then the minutes from each one to all of them, in that order.

    An interchange is placed where its first line in mrt.yaml is.
    """
    names, minutes = travel_minutes(network, {**times.rides, **by_hand})
    where = {
        stop.name: times.stations[stop.code]
        for stops in reversed(list(network.lines.values()))
        for stop in stops
    }
    stations = [
        {"name": name, "lat": round(where[name][0], 5), "lon": round(where[name][1], 5)}
        for name in names
    ]
    return json.dumps({"stations": stations, "minutes": minutes}, separators=(",", ":")) + "\n"


def next_wednesday(today: date) -> date:
    """An ordinary weekday, for OneMap's timetable."""
    return today + timedelta(days=(2 - today.weekday()) % 7 or 7)


if __name__ == "__main__":
    main()
