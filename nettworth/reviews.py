"""Reviews and photos as fetched, and the record of each one kept in SQLite.

The records outlast the raw files, so they hold no text, names, links or images.
"""

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from nettworth.reviews_plus import NEWEST_USED, Label, LabelledReview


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

    @property
    def english(self) -> str:
        return self.translation or self.text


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
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS labels (review_id TEXT PRIMARY KEY, "
            "label TEXT NOT NULL, made_from TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS reviews_collected "
            "(place_id TEXT PRIMARY KEY, date TEXT NOT NULL)"
        )

    def save_reviews(self, reviews: Iterable[Review]) -> None:
        """Add new reviews, and update ones seen before in case the reviewer edited them, or Google
        gave the place a new ID."""
        with self._db:
            self._db.executemany(
                "INSERT INTO reviews VALUES (?, ?, ?, ?, ?) ON CONFLICT (review_id) DO UPDATE "
                "SET place_id = excluded.place_id, date = excluded.date, stars = excluded.stars, "
                "has_text = excluded.has_text",
                [(r.review_id, r.place_id, r.date, r.stars, bool(r.text)) for r in reviews],
            )

    def save_collected(self, place_id: str, day: date) -> None:
        """Remember that the place's newest reviews were fetched on this day."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO reviews_collected VALUES (?, ?)",
                (place_id, day.isoformat()),
            )

    def collected(self, place_id: str) -> str | None:
        """The date the place's reviews were last fetched, or None if they never were."""
        row = self._db.execute(
            "SELECT date FROM reviews_collected WHERE place_id = ?", (place_id,)
        ).fetchone()
        return row[0] if row else None

    def save_photos(self, place_id: str, photos: Iterable[Photo]) -> None:
        with self._db:
            self._db.executemany(
                "INSERT INTO photos VALUES (?, ?, ?) ON CONFLICT (photo_id) DO UPDATE "
                "SET place_id = excluded.place_id",
                [(photo.photo_id, place_id, photo.date) for photo in photos],
            )

    def save_labels(self, labels: Iterable[tuple[str, Label, str]]) -> None:
        """Save (review ID, label, made from). The last is a hash of what the label was based on."""
        with self._db:
            self._db.executemany("INSERT OR REPLACE INTO labels VALUES (?, ?, ?)", labels)

    def labels_made_from(self) -> dict[str, str]:
        """For each labelled review, the hash of what its label was based on."""
        return dict(self._db.execute("SELECT review_id, made_from FROM labels"))

    def labelled(self, place_id: str) -> list[LabelledReview]:
        """The place's labelled reviews, newest first."""
        rows = self._db.execute(
            "SELECT date, stars, label FROM reviews JOIN labels USING (review_id) "
            "WHERE place_id = ? ORDER BY date DESC, review_id",
            (place_id,),
        )
        return [LabelledReview(date, stars, Label(label)) for date, stars, label in rows]

    def counted(self, place_id: str) -> list[str]:
        """The IDs of the reviews that Reviews+ uses: the newest 50 that count, newest first."""
        rows = self._db.execute(
            "SELECT review_id FROM reviews JOIN labels USING (review_id) "
            "WHERE place_id = ? AND label = ? ORDER BY date DESC, review_id LIMIT ?",
            (place_id, Label.COUNTED, NEWEST_USED),
        )
        return [review_id for (review_id,) in rows]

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
