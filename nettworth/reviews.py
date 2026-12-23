"""Reviews and photos as fetched, and the record of each one kept in SQLite.

The records outlast the raw files, so they hold no text, names, links or images.
"""

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Photo:
    photo_id: str
    date: str | None  # when it was uploaded, not when it was taken
    link: str


@dataclass(frozen=True)
class Review:
    review_id: str
    place_id: str
    date: str  # when it was last edited, or posted if it never was
    stars: int
    text: str
    translation: str  # into English. Empty if the review was already in English.
    language: str | None
    photos: tuple[Photo, ...]


@dataclass(frozen=True)
class Fetched:
    reviews: list[Review]  # newest first
    cost_usd: float


class ReviewStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS reviews (review_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, date TEXT NOT NULL, stars INTEGER NOT NULL, "
            "has_text INTEGER NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS photos (photo_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, date TEXT)"
        )

    def save_reviews(self, reviews: Iterable[Review]) -> None:
        """Add new reviews, and update ones seen before in case the reviewer edited them."""
        with self._db:
            self._db.executemany(
                "INSERT INTO reviews VALUES (?, ?, ?, ?, ?) ON CONFLICT (review_id) DO UPDATE "
                "SET date = excluded.date, stars = excluded.stars, has_text = excluded.has_text",
                [(r.review_id, r.place_id, r.date, r.stars, bool(r.text)) for r in reviews],
            )

    def save_photos(self, place_id: str, photos: Iterable[Photo]) -> None:
        with self._db:
            self._db.executemany(
                "INSERT INTO photos VALUES (?, ?, ?) ON CONFLICT (photo_id) DO NOTHING",
                [(photo.photo_id, place_id, photo.date) for photo in photos],
            )

    def reviews(self, place_id: str) -> list[tuple[str, str, int, bool]]:
        """(ID, date, stars, has text) for each review, newest first."""
        rows = self._db.execute(
            "SELECT review_id, date, stars, has_text FROM reviews WHERE place_id = ? "
            "ORDER BY date DESC, review_id",
            (place_id,),
        )
        return [(review_id, date, stars, bool(text)) for review_id, date, stars, text in rows]

    def photos(self, place_id: str) -> list[tuple[str, str | None]]:
        """(ID, date) for each photo, newest first."""
        rows = self._db.execute(
            "SELECT photo_id, date FROM photos WHERE place_id = ? ORDER BY date DESC, photo_id",
            (place_id,),
        )
        return list(rows)
