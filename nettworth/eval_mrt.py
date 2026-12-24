"""Compares the MRT router with OneMap on random pairs of stations, and writes eval/mrt.md.

Use `--tuning` while changing mrt.yaml: it draws other pairs, so the final score is on pairs that
nothing was adjusted to suit.
"""

import json
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from itertools import permutations
from statistics import median
from typing import Any

from nettworth.mrt_table import NETWORK, OUTPUT, ROOT, load_network, next_wednesday
from nettworth.mrt_times import AT_ONCE
from nettworth.onemap import Ask, sign_in, train_journeys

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
    onemap: float

    @property
    def difference(self) -> float:
        return self.ours - self.onemap


def main() -> None:
    tuning = "--tuning" in sys.argv
    day = next_wednesday(date.today())
    ask = sign_in(os.environ.get("ONEMAP_EMAIL", ""), os.environ.get("ONEMAP_PASSWORD", ""))
    seed = TUNING_SEED if tuning else FINAL_SEED
    wait = load_network(NETWORK)[0].wait_seconds / 60
    text = report(compare(json.loads(OUTPUT.read_text()), ask, day, wait, PAIRS, seed), day)
    print(text)
    if not tuning:
        REPORT.write_text(text)


def compare(
    table: Any, ask: Ask, day: date, wait: float, count: int, seed: int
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
        return Comparison(start["name"], end["name"], ours, theirs + wait)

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


def report(found: list[Comparison], day: date) -> str:
    far_off = [one for one in found if abs(one.difference) > CLOSE_MINUTES]
    close = len(found) - len(far_off)
    passed = close * 100 >= PASS_PERCENT * len(found)
    far_off.sort(key=lambda one: -abs(one.difference))
    return "\n".join(
        [
            "# MRT router",
            "",
            f"Written by `make stations-check`. Compares {len(found)} random pairs of stations with "
            f"OneMap's fastest answer by train, leaving at 12:00 on {day:%A} {day.day} {day:%B %Y}. "
            "Both include the same wait for the first train. Neither includes walking to the "
            "first station or from the last.",
            "",
            f"**{'Passed' if passed else 'Failed'}:** {close} of {len(found)} are within "
            f"{CLOSE_MINUTES} minutes. The pass mark is {PASS_PERCENT}%.",
            "",
            f"Half are within {median(abs(one.difference) for one in found):.1f} minutes. In the "
            f"middle, the router is {median(one.difference for one in found):+.1f} minutes from "
            "OneMap (plus means slower).",
            "",
            "| Over 5 minutes apart | Router | OneMap |",
            "|---|---|---|",
            *(f"| {one.start} to {one.end} | {one.ours} | {one.onemap:.0f} |" for one in far_off),
            "",
        ]
    )


if __name__ == "__main__":
    main()
