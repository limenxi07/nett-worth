"""Finds each place's 2 nearest MRT or LRT stations, and the walk from each, with OneMap.

They are kept in SQLite by location, so OneMap is asked once about each spot.
"""

import json
import sqlite3
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from nettworth.areas import distance_m
from nettworth.listings import Listing
from nettworth.mrt_table import NETWORK, TIMES, TRANSFERS, load_network
from nettworth.mrt_times import load_times
from nettworth.onemap import NoAnswer, Point

STATIONS_EACH = 2

Walk = Callable[[Point, Point], int]  # the seconds on foot from one point to another
# Where each station is, by name. An interchange has a location for each of its lines.
Platforms = Mapping[str, Sequence[Point]]


class StationWalkStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS station_walks "
            "(lat REAL, lon REAL, stations TEXT NOT NULL, PRIMARY KEY (lat, lon))"
        )

    def nearest(self, place: Point) -> list[dict[str, Any]] | None:
        """The stations as the app's data file has them, shortest walk first. None if not known."""
        row = self._db.execute(
            "SELECT stations FROM station_walks WHERE lat = ? AND lon = ?", place
        ).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, place: Point, stations: list[dict[str, Any]]) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO station_walks VALUES (?, ?, ?)",
                (*place, json.dumps(stations)),
            )


def station_platforms() -> dict[str, list[Point]]:
    """Every station in the travel time table."""
    where = load_times(TIMES).stations
    platforms: dict[str, list[Point]] = {}
    for stops in load_network(NETWORK, TRANSFERS).lines.values():
        for stop in stops:
            known = platforms.setdefault(stop.name, [])
            if where[stop.code] not in known:
                known.append(where[stop.code])
    return platforms


def location(listing: Listing, changes: Mapping[str, Any]) -> Point:
    """Where the app shows this place, with the owner's corrections."""
    return changes.get("lat", round(listing.lat, 6)), changes.get("lon", round(listing.lon, 6))


def fetch_walks(
    places: Iterable[Point], platforms: Platforms, walk: Walk, store: StationWalkStore
) -> None:
    """Store the walks of each place that has none, or whose nearest stations have changed.

    Each is saved as it arrives, so if OneMap fails, the next run carries on from there.
    """
    for place in dict.fromkeys(places):
        nearest = _nearest_platforms(place, platforms)
        if {one["name"] for one in store.nearest(place) or []} == nearest.keys():
            continue
        seconds = {}
        for name, platform in nearest.items():
            try:
                seconds[name] = walk(platform, place)
            except NoAnswer:
                pass  # there is no way on foot from this one
        if not seconds:
            continue  # the app estimates the walk, and the owner is told
        store.save(
            place,
            [
                # Half a minute rounds up, as in the travel time table.
                {"name": name, "walking_minutes": (seconds[name] + 30) // 60}
                for name in sorted(seconds, key=lambda name: seconds[name])
            ],
        )


def _nearest_platforms(place: Point, platforms: Platforms) -> dict[str, Point]:
    """The nearest stations in a straight line, each with its platform closest to the place."""
    closest = {
        name: min(points, key=lambda point: distance_m(*place, *point))
        for name, points in platforms.items()
    }
    names = sorted(closest, key=lambda name: distance_m(*place, *closest[name]))
    return {name: closest[name] for name in names[:STATIONS_EACH]}
