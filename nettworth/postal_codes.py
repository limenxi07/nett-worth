"""Checks each place against its postal code: Google sometimes has the wrong one, or a wrong pin.

OneMap, the government's map, says where a postal code is. It needs a free account.
"""

import json
import re
import sqlite3
from collections.abc import Callable, Iterable
from pathlib import Path

from nettworth.areas import HawkerCentre, distance_m
from nettworth.listings import Listing
from nettworth.onemap import Point, Send, search, sign_in

FURTHEST_M = 150
PLACE_ID = re.compile(r"[\w-]{20,}")  # Google's IDs, such as ChIJ2ZDgUg0Z2jERXUJpEsR0Oto

# Every building OneMap has at this postal code. Empty if it has none.
Locate = Callable[[str], list[Point]]


def connect(email: str, password: str, send: Send | None = None) -> Locate:
    """The real OneMap."""
    ask = sign_in(email, password, send)

    def locate(postal_code: str) -> list[Point]:
        return [point for found, point in search(ask, postal_code) if found["POSTAL"] == postal_code]

    return locate


class PostalCodeStore:
    """Remembers where postal codes are, because buildings do not move."""

    def __init__(self, path: Path, locate: Locate) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._locate = locate
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS postal_codes (postal_code TEXT PRIMARY KEY, "
            "points TEXT NOT NULL)"
        )

    def points(self, postal_code: str) -> list[Point]:
        row = self._db.execute(
            "SELECT points FROM postal_codes WHERE postal_code = ?", (postal_code,)
        ).fetchone()
        if row:
            return [(lat, lon) for lat, lon in json.loads(row[0])]
        points = self._locate(postal_code)
        if points:  # a new building may be added later, so ask again if there is none
            with self._db:
                self._db.execute(
                    "INSERT INTO postal_codes VALUES (?, ?)", (postal_code, json.dumps(points))
                )
        return points


def why_hidden(
    listing: Listing, centre: HawkerCentre | None, store: PostalCodeStore
) -> str | None:
    """Why this place must not be shown until it is fixed, or None if nothing is wrong."""
    if not listing.name.strip() or not PLACE_ID.fullmatch(listing.place_id):
        return "its Google Maps link would not work"
    # A few stalls have no postal code on Google, but the centre they are in has one.
    postal_code = listing.postal_code or (centre.postal_code if centre else "")
    if not postal_code:
        return "Google gives no postal code"
    points = store.points(postal_code)
    if not points:
        return f"OneMap does not know the postal code {postal_code}"
    nearest = min(_distances(listing, points))
    if nearest > FURTHEST_M:
        return f"it is {nearest:.0f} m from its postal code, {postal_code}"
    return None


def _distances(listing: Listing, points: Iterable[Point]) -> list[float]:
    return [distance_m(listing.lat, listing.lon, lat, lon) for lat, lon in points]
