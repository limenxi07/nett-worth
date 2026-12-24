"""Compares the MRT router with OneMap on random pairs of stations, and writes eval/mrt.md.

OneMap's answer is not always the fastest: it may suggest two changes where one train is quicker. So
if the router is much faster, OneMap is also asked how long the router's route takes, and the router
is compared with whichever is faster. If OneMap knows a faster way, the router still loses.

Use `--tuning` while changing mrt.yaml: it draws other pairs, so that nothing is adjusted to suit
the pairs of the final score.
"""

import json
import os
import random
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from itertools import groupby, pairwise, permutations
from statistics import median
from typing import Any

from nettworth.mrt_by_hand import load_set_times, rides_by_hand
from nettworth.mrt_router import Network, Platform, Stop, fastest_route
from nettworth.mrt_table import (
    BY_HAND,
    NETWORK,
    OUTPUT,
    ROOT,
    TIMES,
    TRANSFERS,
    all_rides,
    load_network,
    next_wednesday,
)
from nettworth.mrt_times import (
    AT_ONCE,
    Times,
    closest_platforms,
    is_station,
    load_times,
    train_seconds,
)
from nettworth.onemap import Ask, sign_in, train_journeys, walking_seconds

REPORT = ROOT / "eval/mrt.md"
PAIRS = 200
CLOSE_MINUTES = 5
PASS_PERCENT = 98
# OneMap's trains pass Teck Lee without stopping, so it walks people there from the next station.
NOT_IN_ONEMAP = {"Teck Lee"}
MOST_STOPS_APART = 8  # either side of a change, when asking OneMap about it
FINAL_SEED, TUNING_SEED = 2028, 1


@dataclass(frozen=True)
class Comparison:
    start: str
    end: str
    ours: int
    onemap: float  # OneMap's own answer
    onemap_on_our_route: float | None = None  # what OneMap takes on the router's route, if asked

    @property
    def fastest(self) -> float:
        if self.onemap_on_our_route is None:
            return self.onemap
        return min(self.onemap, self.onemap_on_our_route)


def far_apart(ours: float, theirs: float) -> bool:
    return abs(ours - theirs) > CLOSE_MINUTES


def main() -> None:
    tuning = "--tuning" in sys.argv
    day = next_wednesday(date.today())
    ask = sign_in(os.environ.get("ONEMAP_EMAIL", ""), os.environ.get("ONEMAP_PASSWORD", ""))
    seed = TUNING_SEED if tuning else FINAL_SEED
    network, times = load_network(NETWORK, TRANSFERS), load_times(TIMES)
    by_hand = rides_by_hand(load_set_times(BY_HAND))
    rides = all_rides(network, times, by_hand)

    def time_route(start: str, end: str) -> float | None:
        route = fastest_route(network, rides, times.walks, start, end)
        return route_minutes(network, times, ask, day, route)

    def first_wait(start: str, end: str) -> float:
        return wait_minutes(network, start, end)

    table = json.loads(OUTPUT.read_text())
    text = report(*compare(table, ask, day, first_wait, time_route, PAIRS, seed), day)
    print("Tuning pairs, not saved.\n" if tuning else "", text, sep="")
    if not tuning:
        REPORT.write_text(text)


def wait_minutes(network: Network, start: str, end: str) -> float:
    """Our wait for a train between these two platform codes. Lines that share one can differ."""
    for line, stops in network.lines.items():
        if {start, end} <= {stop.code for stop in stops}:
            return network.wait(line) / 60
    return network.wait_seconds / 60


def compare(
    table: Any,
    ask: Ask,
    day: date,
    first_wait: Callable[[str, str], float],
    time_route: Callable[[str, str], float | None],
    count: int,
    seed: int,
) -> tuple[list[Comparison], int]:
    """Our minutes and OneMap's for this many random pairs.

    Pairs OneMap has no train for are replaced with others. Also returns how many were.

    OneMap has you leave just in time for the first train, so our wait for it is added to its time.
    """
    stations = table["stations"]
    known = [i for i, station in enumerate(stations) if station["name"] not in NOT_IN_ONEMAP]
    pairs = list(permutations(known, 2))
    random.Random(seed).shuffle(pairs)

    def one(pair: tuple[int, int]) -> Comparison | None:
        start, end = (stations[index] for index in pair)
        points = [(station["lat"], station["lon"]) for station in (start, end)]
        journeys = train_journeys(ask, points[0], points[1], day)
        theirs = onemap_minutes(journeys, start["name"], end["name"], first_wait)
        if theirs is None:
            return None
        ours = table["minutes"][pair[0]][pair[1]]
        much_faster = ours < theirs and far_apart(ours, theirs)
        on_our_route = time_route(start["name"], end["name"]) if much_faster else None
        return Comparison(start["name"], end["name"], ours, theirs, on_our_route)

    found: list[Comparison] = []
    asked = 0
    with ThreadPoolExecutor(AT_ONCE) as pool:
        while pairs and len(found) < count:
            needed = count - len(found)
            batch, pairs = pairs[:needed], pairs[needed:]
            asked += needed
            found += [result for result in pool.map(one, batch) if result]
    return found, asked - len(found)


def onemap_minutes(
    journeys: list[Any], start: str, end: str, first_wait: Callable[[str, str], float]
) -> float | None:
    """The fastest journey that uses a train, with our wait for the first one.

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
            first = trains[0]
            wait = first_wait(first["from"]["stopCode"], first["to"]["stopCode"])
            minutes.append(seconds / 60 + wait)
    return min(minutes, default=None)


def _is_at(stop: Any, station: str) -> bool:
    return is_station(stop["name"], station)


def route_minutes(
    network: Network, times: Times, ask: Ask, day: date, route: Sequence[Platform]
) -> float | None:
    """How long OneMap takes on the router's route. None if OneMap has no such train or change.

    Only the wait for the first train is ours. The rest is asked of OneMap, so if our rides, walks or
    later waits are too short, this shows it.
    """
    stops = {(line, one.name): one for line, found in network.lines.items() for one in found}
    (_, start), *platforms, (_, end) = route
    trains = [
        [stops[platform] for platform in train]
        for _, train in groupby(platforms, key=lambda platform: platform[0])
    ]
    if not trains:
        return _walk(network, times, ask, start, end) / 60
    parts: list[float | None] = [
        _walk(network, times, ask, start, platforms[0][1]),
        network.wait(platforms[0][0]),
        _walk(network, times, ask, platforms[-1][1], end),
    ]
    parts += [train_seconds(ask, times.stations, one[0], one[-1], day) for one in trains]
    parts += [change_seconds(ask, times, one, other, day) for one, other in pairwise(trains)]
    known = [part for part in parts if part is not None]
    return sum(known) / 60 if len(known) == len(parts) else None


def _walk(network: Network, times: Times, ask: Ask, start: str, end: str) -> int:
    if start == end:
        return 0
    a, b = closest_platforms(network, times, start, end)
    return walking_seconds(ask, times.stations[a.code], times.stations[b.code])


def change_seconds(
    ask: Ask, times: Times, leaving: Sequence[Stop], boarding: Sequence[Stop], day: date
) -> int | None:
    """From one train's arrival to the next one's departure: the walk between them, and the wait.

    `leaving` and `boarding` are the stops of the two trains. OneMap is asked for the journey from
    one stop before the change to one stop after it. If it goes another way, such as on foot, it is
    asked again from further along both trains.
    """
    wanted = (leaving[-1].code, boarding[0].code)
    for apart in range(1, min(MOST_STOPS_APART, max(len(leaving), len(boarding)) - 1) + 1):
        before = leaving[max(-1 - apart, -len(leaving))]
        after = boarding[min(apart, len(boarding) - 1)]
        for journey in train_journeys(
            ask, times.stations[before.code], times.stations[after.code], day
        ):
            trains = [leg for leg in journey["legs"] if leg["transitLeg"]]
            for one, other in pairwise(trains):
                if (one["to"]["stopCode"], other["from"]["stopCode"]) == wanted:
                    return int(other["startTime"] - one["endTime"]) // 1000
    return None


def report(found: list[Comparison], replaced: int, day: date) -> str:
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
            f"OneMap, leaving at 12:00 on {day:%A} {day.day} {day:%B %Y}. Both include our wait "
            "for their first train, which depends on its line. Neither includes walking to the first station or from the last. "
            f"{replaced} pairs were replaced because OneMap had no train for them.",
            "",
            f"**{'Passed' if passed else 'Failed'}:** {close} of {len(found)} are within "
            f"{CLOSE_MINUTES} minutes of OneMap's fastest. The pass mark is {PASS_PERCENT}%.",
            "",
            f"Against OneMap's own answers alone, {len(found) - len(listed)} of {len(found)} are. "
            "Those are not always its fastest: it may suggest changing trains where staying on one "
            f"is quicker. So where the router is over {CLOSE_MINUTES} minutes faster, OneMap is also "
            "asked for each train, change and walk on the router's route, and the faster of its two times "
            "is used.",
            "",
            "Pairs with Teck Lee are left out, because OneMap's trains do not stop there. Its time "
            "for a change of trains is taken from up to "
            f"{MOST_STOPS_APART} stops either side, if it goes another way from closer. "
            "Both rules help the score. Some of the router's journeys start or end with a walk of up "
            "to 12 minutes to another station, and a few are only that walk.",
            "",
            "**Earlier scores.** On 24 December 2026 the router got 88 of 100 against OneMap's own "
            "answers alone, which failed a mark of 90%. The owner then agreed to use OneMap's "
            "fastest, and it got 95 of 100. The owner asked for 98%, so the router was improved "
            "using other pairs: ride times for each direction, a wait for each line, and walks to "
            "and from stations nearby. The two rules about Teck Lee and changes of trains were "
            "added then too. On 200 new pairs it got 197.",
            "",
            "**Walks between trains.** Since then, they are ones people have timed on foot, from "
            "`mrt_transfers.yaml`, instead of OneMap's. At Caldecott, Chinatown, Expo, Marina Bay and "
            "Outram Park the two differ by over 2 minutes, so some of the differences below may be "
            "OneMap's mistake. The pairs of this score were first drawn after that change.",
            "",
            f"Half are within {median(map(abs, differences)):.1f} minutes. In the middle, the "
            f"router is {median(differences):+.1f} minutes from OneMap (plus means slower).",
            "",
            f"Over {CLOSE_MINUTES} minutes from OneMap's own answer, in minutes:",
            "",
            "| Journey | Router | OneMap's answer | OneMap on the router's route | Result |",
            "|---|---|---|---|---|",
            *(
                f"| {one.start} to {one.end} | {one.ours} | {one.onemap:.0f} | "
                f"{_minutes(one.onemap_on_our_route)} | "
                f"{'Too far' if far_apart(one.ours, one.fastest) else 'Close'} |"
                for one in listed
            ),
            "",
        ]
    )


def _minutes(minutes: float | None) -> str:
    return "Not timed" if minutes is None else f"{minutes:.0f}"


if __name__ == "__main__":
    main()
