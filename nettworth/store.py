"""Keeps listings in SQLite, and is the only code that knows gosom's output format.

Raw gosom rows include sample reviews with names and text. Only the fields named in
`_parse` are copied, so none of that reaches the database.
"""

import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from nettworth.listings import Listing


class ListingStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS listings (place_id TEXT PRIMARY KEY, data TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS published "
            "(position INTEGER PRIMARY KEY, place_id TEXT NOT NULL, hawker_centre TEXT)"
        )

    def replace_from(self, raw_files: Iterable[Path], collected: date) -> None:
        """Replace every stored listing with the ones in these files, scraped on this date.

        Either all of it happens or none of it does, so a bad file keeps the old data.
        """
        with self._db:
            self._db.execute("DELETE FROM listings")
            for path in raw_files:
                with path.open(encoding="utf-8") as lines:
                    for line in lines:
                        self._save(_parse(json.loads(line), collected))

    def all(self) -> list[Listing]:
        rows = self._db.execute("SELECT data FROM listings ORDER BY place_id")
        return [_from_json(data) for (data,) in rows]

    def save_published(self, places: Mapping[str, str | None]) -> None:
        """Remember which places the last refresh put in the app: ID to hawker centre, if any."""
        with self._db:
            self._db.execute("DELETE FROM published")
            self._db.executemany(
                "INSERT INTO published (place_id, hawker_centre) VALUES (?, ?)", places.items()
            )

    def published(self) -> dict[str, str | None]:
        """The places of the last refresh, or none if there has not been one."""
        rows = self._db.execute(
            "SELECT place_id, hawker_centre FROM published ORDER BY position"
        )
        return dict(rows)

    def _save(self, listing: Listing) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO listings VALUES (?, ?)",
            (listing.place_id, json.dumps(asdict(listing), ensure_ascii=False)),
        )


def place_ids(raw_files: Iterable[Path]) -> set[str]:
    """The IDs of every place in these scraper output files."""
    ids: set[str] = set()
    for path in raw_files:
        with path.open(encoding="utf-8") as lines:
            ids.update(json.loads(line)["place_id"] for line in lines)
    return ids


def _parse(row: dict[str, Any], collected: date) -> Listing:
    photos = [row["thumbnail"], *(image["image"] for image in row["images"] or [])]
    return Listing(
        place_id=row["place_id"],
        name=row["title"],
        categories=tuple(row["categories"] or [row["category"]]),
        review_count=row["review_count"],
        lat=row["latitude"],
        lon=row["longtitude"],  # the scraper's own spelling
        address=row["address"],
        postal_code=row["complete_address"]["postal_code"],
        rating=row["review_rating"] or None,
        price_level=row["price_range"],
        maps_link=row["link"],
        menu_link=row["menu"]["link"],
        website=row["web_site"] or "",
        photo_links=tuple(photo for photo in photos if photo),
        hours=row["open_hours"] or {},
        popular_times=row["popular_times"] or {},
        # Otherwise `status` is empty or a short blurb such as "Brunch".
        closed=row["status"] == "CLOSED",
        collected=collected.isoformat(),
    )


def _from_json(data: str) -> Listing:
    values = json.loads(data)
    values["categories"] = tuple(values["categories"])
    values["photo_links"] = tuple(values["photo_links"])
    return Listing(**values)
