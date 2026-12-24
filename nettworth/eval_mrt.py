"""Compares the MRT router with OneMap on random pairs of stations, and writes eval/mrt.md.

OneMap's answer is not always the fastest: it may suggest two changes where one train is quicker. So
if the router is much faster, OneMap's own trains on the router's route are timed too, and the
router is compared with whichever is faster. If OneMap knows a faster way, the router still loses.

Use `--tuning` while changing mrt.yaml: it draws other pairs, so the final score is on pairs that
nothing was adjusted to suit.
"""

import json
import os
import random
import sys
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from itertools import permutations
from statistics import median
from typing import Any

from nettworth.mrt_router import Network, fastest_trains
from nettworth.mrt_table import NETWORK, OUTPUT, ROOT, TIMES, load_network, next_wednesday
from nettworth.mrt_times import AT_ONCE, load_times, train_seconds
from nettworth.onemap import Ask, Point, sign_in, train_journeys

REPORT = ROOT / "eval/mrt.md"
PAIRS = 100
CLOSE_MINUTES = 5
PASS_PERCENT = 90
FINAL_SEED, TUNING_SEED = 16, 1


@dataclass(frozen=True)
class Comparison:
    start: str
    end: str
    ours: int
    onemap: float  # OneMap's own answer
    our_route: float | None = None  # the router's route by OneMap's trains, if it was timed

    @property
    def fastest(self) -> float:
        return self.onemap if self.our_route is None else min(self.onemap, self.our_route)


def far_apart(ours: float, theirs: float) -> bool:
    return abs(ours - theirs) > CLOSE_MINUTES


def main() -> None:
    tuning = "--tuning" in sys.argv
    day = next_wednesday(date.today())
    ask = sign_in(os.environ.get("ONEMAP_EMAIL", ""), os.environ.get("ONEMAP_PASSWORD", ""))
    seed = TUNING_SEED if tuning else FINAL_SEED
    network, by_hand = load_network(NETWORK)
    times = load_times(TIMES)
    rides = {**times.rides, **by_hand}

    def time_route(start: str, end: str) -> float | None:
        return route_minutes(network, rides, times.stations, ask, day, start, end)

    table = json.loads(OUTPUT.read_text())
    wait = network.wait_seconds / 60
    text = report(compare(table, ask, day, wait, time_route, PAIRS, seed), day)
    print(text)
    if not tuning:
        REPORT.write_text(text)


def compare(
    table: Any,
    ask: Ask,
    day: date,
    wait: float,
    time_route: Callable[[str, str], float | None],
    count: int,
    seed: int,
) -> list[Comparison]:
    """Our minutes and OneMap's for this many random pairs. Skips pairs OneMap has no train for.

    OneMap has you leave just in time for the first train, so our usual wait is added to its time.
    """
    stations = table["stations"]
    pairs = list(permutations(range(len(stations)), 2))
    random.Random(seed).shuffle(pairs)

    def one(pair: tuple[int, int]) -> Comparison | None:
        start, end = (stations[index] for index in pair)
        points = [(station["lat"], station["lon"]) for station in (start, end)]
        journeys = train_journeys(ask, points[0], points[1], day)
        theirs = onemap_minutes(journeys, start["name"], end["name"])
        if theirs is None:
            return None
        ours = table["minutes"][pair[0]][pair[1]]
        theirs += wait
        much_faster = ours < theirs and far_apart(ours, theirs)
        our_route = time_route(start["name"], end["name"]) if much_faster else None
        return Comparison(start["name"], end["name"], ours, theirs, our_route)

    found: list[Comparison] = []
    with ThreadPoolExecutor(AT_ONCE) as pool:
        while pairs and len(found) < count:
            needed = count - len(found)
            batch, pairs = pairs[:needed], pairs[needed:]
            found += [result for result in pool.map(one, batch) if result]
    return found


def onemap_minutes(journeys: list[Any], start: str, end: str) -> float | None:
    """The fastest journey that uses a train, without the wait for the first one.

    The walks to the start station's platform and from the end station's are left out, because the
    app adds its own. A walk to a train at some other station is part of the journey, so it counts.
    """
    minutes = []
    for journey in journeys:
        legs = journey["legs"]
        trains = [leg for leg in legs if leg["transitLeg"]]
        if trains:
            seconds = journey["duration"]
            if legs[0] is not trains[0] and _is_at(trains[0]["from"], start):
                seconds -= legs[0]["duration"]
            if legs[-1] is not trains[-1] and _is_at(trains[-1]["to"], end):
                seconds -= legs[-1]["duration"]
            minutes.append(seconds / 60)
    return min(minutes, default=None)


def _is_at(stop: Any, station: str) -> bool:
    name = station.upper()
    return stop["name"] in (f"{name} MRT STATION", f"{name} LRT STATION")


def route_minutes(
    network: Network,
    rides: Mapping[str, int],
    where: dict[str, Point],
    ask: Ask,
    day: date,
    start: str,
    end: str,
) -> float | None:
    """The router's route, with each train timed by OneMap. None if OneMap has no such train.

    The walks between trains and the waits are the router's own, from mrt.yaml.
    """
    stops = {(line, stop.name): stop for line, stops in network.lines.items() for stop in stops}
    trains = fastest_trains(network, rides, start, end)
    seconds = network.wait_seconds * len(trains)
    for _, (_, interchange) in trains[:-1]:
        seconds += network.transfer_seconds_at.get(interchange, network.transfer_seconds)
    for board, leave in trains:
        train = train_seconds(ask, where, stops[board], stops[leave], day)
        if train is None:
            return None
        seconds += train
    return seconds / 60


def report(found: list[Comparison], day: date) -> str:
    listed = [one for one in found if far_apart(one.ours, one.onemap)]
    listed.sort(key=lambda one: -abs(one.ours - one.fastest))
    close = sum(not far_apart(one.ours, one.fastest) for one in found)
    passed = close * 100 >= PASS_PERCENT * len(found)
    differences = [one.ours - one.fastest for one in found]
    return "\n".join(
        [
            "# MRT router",
            "",
            f"Written by `make stations-check`. Compares {len(found)} random pairs of stations with "
            f"OneMap, leaving at 12:00 on {day:%A} {day.day} {day:%B %Y}. Both include the same wait "
            "for the first train. Neither includes walking to the first station or from the last.",
            "",
            f"**{'Passed' if passed else 'Failed'}:** {close} of {len(found)} are within "
            f"{CLOSE_MINUTES} minutes of OneMap's fastest. The pass mark is {PASS_PERCENT}%.",
            "",
            f"Against OneMap's own answers alone, {len(found) - len(listed)} of {len(found)} are. "
            "Those are not always its fastest: it may suggest changing trains where staying on one "
            f"is quicker. So where the router is over {CLOSE_MINUTES} minutes faster, the router's "
            "route is timed with OneMap's trains too, and the faster of the two is used. The walks "
            "and waits between those trains are the router's own.",
            "",
            f"Half are within {median(map(abs, differences)):.1f} minutes. In the middle, the "
            f"router is {median(differences):+.1f} minutes from OneMap (plus means slower).",
            "",
            f"Over {CLOSE_MINUTES} minutes from OneMap's own answer, in minutes:",
            "",
            "| Journey | Router | OneMap's answer | OneMap's trains, router's route | Result |",
            "|---|---|---|---|---|",
            *(
                f"| {one.start} to {one.end} | {one.ours} | {one.onemap:.0f} | "
                f"{'Not timed' if one.our_route is None else f'{one.our_route:.0f}'} | "
                f"{'Too far' if far_apart(one.ours, one.fastest) else 'Close'} |"
                for one in listed
            ),
            "",
        ]
    )


if __name__ == "__main__":
    main()
