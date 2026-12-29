"""Compares the app's whole journeys with OneMap's public transport, and writes eval/journeys.md.

A whole journey is from a starting point, by train or bus, to a place to eat. Each random pair has a
random place from the app, and a starting point near a random station. Its time in the app comes from
the app's own code (app/eval/run.ts). OneMap is then asked for the same journey, door to door.

The seed was chosen before any of its journeys were seen. Never change it, or the router, to suit
the score.
"""

import json
import os
import random
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from itertools import islice
from math import inf
from statistics import median
from typing import Any

from nettworth.mrt_table import OUTPUT as STATIONS
from nettworth.mrt_table import ROOT, next_wednesday
from nettworth.onemap import Ask, OneMapError, Point, sign_in, transit_journeys
from nettworth.publish import OUTPUT as PLACES

REPORT = ROOT / "eval/journeys.md"
JOURNEYS = 100
CLOSE_MINUTES = 10
PASS_PERCENT = 80
SEED = 2029  # not 17, which drew the 40 journeys of ticket 17's first look
SPREAD = 0.007  # degrees, about 780 m: how far north, south, east or west of the station to start
SINGAPORE_IS_AHEAD = timedelta(hours=8)


@dataclass(frozen=True)
class Pair:
    station: str  # the random one the starting point is near. The app may use others
    start: Point
    place: Any  # as in the app's data file


@dataclass(frozen=True)
class AppJourney:
    minutes: int
    route: str


@dataclass(frozen=True)
class Comparison:
    pair: Pair
    app: AppJourney | None  # None if the app finds no way
    onemap: float  # minutes from 12:00 until OneMap's fastest journey arrives
    onemap_route: str

    @property
    def difference(self) -> float | None:
        """Plus if the app says it takes longer."""
        return self.app.minutes - self.onemap if self.app else None

    @property
    def close(self) -> bool:
        return self.difference is not None and abs(self.difference) <= CLOSE_MINUTES


AskApp = Callable[[Sequence[Pair]], list[AppJourney | None]]


def main() -> None:
    day = next_wednesday(date.today())  # app/server/start.ts asks about the same day
    ask = sign_in(os.environ.get("ONEMAP_EMAIL", ""), os.environ.get("ONEMAP_PASSWORD", ""))
    stations = json.loads(STATIONS.read_text())["stations"]
    places = json.loads(PLACES.read_text())["places"]
    try:
        found, replaced = compare(random_pairs(stations, places, SEED), ask, ask_app, day, JOURNEYS)
    except OneMapError as error:
        sys.exit(f"{error}\nThe last report was not changed.")
    text = report(found, replaced, len(places), day)
    print(text)
    REPORT.write_text(text)


def random_pairs(stations: Sequence[Any], places: Sequence[Any], seed: int) -> Iterator[Pair]:
    """Endless random pairs, always the same ones for a seed, a list of stations and one of places."""
    chance = random.Random(seed)
    while True:
        station, place = chance.choice(stations), chance.choice(places)
        lat = round(station["lat"] + chance.uniform(-SPREAD, SPREAD), 5)
        lon = round(station["lon"] + chance.uniform(-SPREAD, SPREAD), 5)
        yield Pair(station["name"], (lat, lon), place)


def compare(
    pairs: Iterator[Pair], ask: Ask, ask_app: AskApp, day: date, count: int
) -> tuple[list[Comparison], int]:
    """The app's minutes and OneMap's for this many pairs.

    A pair OneMap has no journey for, such as one that starts in the sea, is replaced with the next.
    Also returns how many were. If only the app has none, the pair stays, and counts as too far.
    """
    replaced = 0

    def with_onemap() -> Iterator[tuple[Pair, float, str]]:
        nonlocal replaced
        for pair in pairs:
            end = (pair.place["lat"], pair.place["lon"])
            journeys = transit_journeys(ask, pair.start, end, day)
            if journeys:
                yield pair, *fastest(journeys, day)
            else:
                replaced += 1

    asked = list(islice(with_onemap(), count))
    answers = ask_app([pair for pair, _, _ in asked])
    found = [
        Comparison(pair, app, minutes, route)
        for (pair, minutes, route), app in zip(asked, answers, strict=True)
    ]
    return found, replaced


def fastest(journeys: Sequence[Any], day: date) -> tuple[float, str]:
    """Minutes from 12:00 until the first of these journeys to arrive, and what it uses.

    OneMap's own `duration` starts when you leave home, just in time for the first bus or train. So
    it leaves out the wait for that one, which the app's time includes.
    """
    noon = datetime.combine(day, time(12), UTC) - SINGAPORE_IS_AHEAD
    first = min(journeys, key=lambda journey: journey["endTime"])
    arrives = datetime.fromtimestamp(first["endTime"] / 1000, UTC)
    rides = [
        f"{'bus' if leg['mode'] == 'BUS' else 'train'} {leg['route']}"
        for leg in first["legs"]
        if leg["transitLeg"]
    ]
    return (arrives - noon).total_seconds() / 60, ", ".join(rides) or "walk"


def ask_app(pairs: Sequence[Pair]) -> list[AppJourney | None]:
    """The app's own answers. Its code is in TypeScript, so Node runs it."""
    questions = [
        {
            "start": {"lat": pair.start[0], "lon": pair.start[1]},
            "place": {key: pair.place[key] for key in ("lat", "lon", "nearest_stations")},
        }
        for pair in pairs
    ]
    run = subprocess.run(
        ["node", "eval/run.ts"],
        cwd=ROOT / "app", input=json.dumps(questions), stdout=subprocess.PIPE, text=True,
    )  # fmt: skip
    if run.returncode:
        raise OneMapError("The app's code failed. The reason is above.")
    return [
        AppJourney(answer["minutes"], answer["route"]) if answer else None
        for answer in json.loads(run.stdout)
    ]


def report(found: Sequence[Comparison], replaced: int, places: int, day: date) -> str:
    close = sum(one.close for one in found)
    passed = close * 100 >= PASS_PERCENT * len(found)
    differences = [one.difference for one in found if one.difference is not None]
    nearer = sum(abs(difference) <= 5 for difference in differences)
    no_way = len(found) - len(differences)
    listed = [one for one in found if one.difference is None or abs(one.difference) > 5]
    listed.sort(key=lambda one: inf if one.difference is None else abs(one.difference), reverse=True)
    return "\n".join(
        [
            "# Whole journeys",
            "",
            f"Written by `make journeys-check`. Compares {len(found)} random journeys to places in "
            f"the app with OneMap's public transport, leaving at 12:00 on {day:%A} {day.day} "
            f"{day:%B %Y}. Both times start at 12:00, so both include the wait for the first bus or "
            f"train. The app has {places} places, so some are used more than once. Each journey "
            "starts at a random spot up to about 780 m north or south, and 780 m east or west, of a "
            f"random MRT or LRT station. {replaced} were replaced because OneMap had no journey, "
            "such as from a spot in the sea.",
            "",
            f"**{'Passed' if passed else 'Failed'}:** {close} of {len(found)} are within "
            f"{CLOSE_MINUTES} minutes of OneMap's fastest. The pass mark is {PASS_PERCENT}%.",
            "",
            f"{nearer} are within 5 minutes. Half are within {median(map(abs, differences)):.1f} "
            f"minutes. In the middle, the app is {median(differences):+.1f} minutes from OneMap "
            f"(plus means the app says it takes longer). The app found no way for {no_way}.",
            "",
            "**What this does not show.** The app also asks OneMap for the way to the first station "
            "and the walk from the last, so this tests the train times and how the parts are put "
            "together, not whether OneMap is right. Starts far from any station are not tested. The app looks for the best "
            "pair of stations, so it can miss a faster direct bus.",
            "",
            "Over 5 minutes from OneMap, in whole minutes. A difference of 10 that is marked Too far is "
            "just over 10:",
            "",
            "| Near | To | App | OneMap | Difference | The app's way | OneMap's rides | Result |",
            "|---|---|---|---|---|---|---|---|",
            *(
                f"| {one.pair.station} | {one.pair.place['name'].replace('|', '/')} | "
                + (f"{one.app.minutes} | " if one.app else "None | ")
                + f"{one.onemap:.0f} | "
                + (f"{one.difference:+.0f} | " if one.difference is not None else "| ")
                + f"{one.app.route if one.app else ''} | {one.onemap_route} | "
                + f"{'Close' if one.close else 'Too far'} |"
                for one in listed
            ),
            "",
        ]
    )


if __name__ == "__main__":
    main()
