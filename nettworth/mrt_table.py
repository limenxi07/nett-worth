"""Writes the station-to-station table the app looks travel times up in: `make stations`."""

import json
import os
import sys
from collections.abc import Mapping
from datetime import date, timedelta
from pathlib import Path

import yaml

from nettworth.mrt_by_hand import in_both_directions, load_set_times, rides_by_hand
from nettworth.mrt_router import Network, Stop, ride_name, travel_minutes
from nettworth.mrt_times import Times, fetch_missing, load_times, save_times
from nettworth.onemap import OneMapError, sign_in

ROOT = Path(__file__).parent.parent
NETWORK = ROOT / "mrt.yaml"
TIMES = ROOT / "mrt_times.json"
BY_HAND = ROOT / "mrt_by_hand.yaml"
TRANSFERS = ROOT / "mrt_transfers.yaml"
OUTPUT = ROOT / "app/public/data/stations.json"


def main() -> None:
    network = load_network(NETWORK, TRANSFERS)
    by_hand = rides_by_hand(load_set_times(BY_HAND))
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
        sys.exit(f"OneMap has no usable time for {rides}. Set them in {BY_HAND.name}.")
    OUTPUT.write_text(table(network, times, by_hand))
    print(f"Wrote {OUTPUT.relative_to(ROOT)}.")


def load_network(path: Path, transfers: Path) -> Network:
    data = yaml.safe_load(path.read_text())
    network = Network(
        lines={
            line: tuple(Stop(*stop.split(" ", 1)) for stop in stops)
            for line, stops in data["lines"].items()
        },
        stop_seconds=data["stop_seconds"],
        wait_seconds=round(data["wait_minutes"] * 60),
        wait_seconds_on={
            line: round(minutes * 60) for line, minutes in data["wait_minutes_on"].items()
        },
        longest_walk_seconds=data["longest_walk_minutes"] * 60,
        transfer_seconds=in_both_directions(load_set_times(transfers)),
    )
    if unknown := network.wait_seconds_on.keys() - network.lines.keys():
        raise ValueError(f"{path.name} has waits for {sorted(unknown)}, which are not lines.")
    return network


def table(network: Network, times: Times, by_hand: Mapping[str, int]) -> str:
    """Every station and where it is, then the minutes from each one to all of them, in that order.

    An interchange is placed where its first line in mrt.yaml is.
    """
    needed = {name for *_, name in network.transfers}
    if unknown := network.transfer_seconds.keys() - needed:
        raise ValueError(f"{TRANSFERS.name} has {sorted(unknown)}, where no lines meet.")
    if missing := needed - network.transfer_seconds.keys():
        raise ValueError(f"{TRANSFERS.name} needs a walk between {sorted(missing)}.")
    names, minutes = travel_minutes(network, all_rides(network, times, by_hand), times.walks)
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


def all_rides(network: Network, times: Times, by_hand: Mapping[str, int]) -> dict[str, int]:
    """OneMap's ride times, and those set by hand, which win."""
    needed = {ride_name(*ride) for ride in network.rides}
    if unknown := by_hand.keys() - needed:
        raise ValueError(f"{BY_HAND.name} has {sorted(unknown)}, which are not on any line.")
    rides = {**times.rides, **by_hand}
    if missing := needed - rides.keys():
        raise ValueError(f"No time is saved for {sorted(missing)}. Run `make stations` first.")
    return rides


def next_wednesday(today: date) -> date:
    """An ordinary weekday, for OneMap's timetable."""
    return today + timedelta(days=(2 - today.weekday()) % 7 or 7)


if __name__ == "__main__":
    main()
