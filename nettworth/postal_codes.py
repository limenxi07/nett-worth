"""Checks each place against its postal code: Google sometimes has the wrong one, or a wrong pin.

OneMap, the government's map, says where a postal code is. It needs a free account.
"""

import json
import re
import sqlite3
from collections.abc import Callable, Iterable
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from nettworth.areas import HawkerCentre, distance_m
from nettworth.listings import Listing

FURTHEST_M = 150
ONEMAP = "https://www.onemap.gov.sg/api"
PLACE_ID = re.compile(r"[\w-]{20,}")  # Google's IDs, such as ChIJ2ZDgUg0Z2jERXUJpEsR0Oto

Point = tuple[float, float]  # latitude and longitude
# Every building OneMap has at this postal code. Empty if it has none.
Locate = Callable[[str], list[Point]]
# Takes an address, a body if there is something to send, and the headers. Returns the answer.
Send = Callable[[str, dict[str, str] | None, dict[str, str]], Any]


class OneMapError(Exception):
    pass


def connect(email: str, password: str, send: Send | None = None) -> Locate:
    """The real OneMap. Signs in at the first question, so a wrong password shows up early."""
    send = send or _send
    token = ""

    def locate(postal_code: str) -> list[Point]:
        nonlocal token
        if not token:
            account = {"email": email, "password": password}
            token = send(f"{ONEMAP}/auth/post/getToken", account, {}).get("access_token", "")
            if not token:
                raise OneMapError("OneMap did not accept ONEMAP_EMAIL and ONEMAP_PASSWORD.")
        query = {"searchVal": postal_code, "returnGeom": "Y", "getAddrDetails": "Y", "pageNum": 1}
        address = f"{ONEMAP}/common/elastic/search?{urlencode(query)}"
        answer = send(address, None, {"Authorization": token})
        if "results" not in answer:
            raise OneMapError(f"OneMap refused the search: {str(answer)[:200]}")
        return [
            (float(found["LATITUDE"]), float(found["LONGITUDE"]))
            for found in answer["results"]
            if found["POSTAL"] == postal_code
        ]

    return locate


def _send(address: str, body: dict[str, str] | None, headers: dict[str, str]) -> Any:
    data = json.dumps(body).encode() if body else None
    request = Request(address, data, {**headers, "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=30) as answer:
            return json.load(answer)
    except (OSError, HTTPException, ValueError) as error:  # the address never has the password
        raise OneMapError(f"Could not use OneMap: {error}") from error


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
