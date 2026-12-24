"""Keeps in SQLite which reviews suggest a date night, and each place's answer.

It outlasts the raw reviews and holds none of their text. Only whether a place has the tag is ever
shown (spec 6.14).
"""

import sqlite3
from collections.abc import Iterable
from pathlib import Path

from nettworth.date_night import NEWEST_REVIEWS, DateNight


class DateNightStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS review_date_night (review_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, date TEXT NOT NULL, suggests INTEGER NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS place_date_night (place_id TEXT PRIMARY KEY, "
            "answer TEXT NOT NULL, reviews INTEGER NOT NULL, updated TEXT NOT NULL)"
        )

    def save_reviews(self, rows: Iterable[tuple[str, str, str, bool]]) -> None:
        """Save (review ID, place ID, date, whether it suggests a date night) for each review."""
        with self._db:
            self._db.executemany(
                "INSERT OR REPLACE INTO review_date_night VALUES (?, ?, ?, ?)", rows
            )

    def read(self, place_id: str) -> set[str]:
        """The IDs of the place's reviews that were looked at."""
        rows = self._db.execute(
            "SELECT review_id FROM review_date_night WHERE place_id = ?", (place_id,)
        )
        return {review_id for (review_id,) in rows}

    def reviews_suggesting(self, place_id: str) -> int:
        """How many of the place's newest reviews suggest a date night."""
        rows = self._db.execute(
            "SELECT suggests FROM review_date_night WHERE place_id = ? "
            "ORDER BY date DESC, review_id LIMIT ?",
            (place_id, NEWEST_REVIEWS),
        )
        return sum(suggests for (suggests,) in rows)

    def save_answer(self, place_id: str, answer: DateNight, reviews: int, updated: str) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO place_date_night VALUES (?, ?, ?, ?)",
                (place_id, answer, reviews, updated),
            )

    def answer(self, place_id: str) -> tuple[DateNight, int] | None:
        """The place's last answer and how many reviews suggested it, or None if there is none."""
        row = self._db.execute(
            "SELECT answer, reviews FROM place_date_night WHERE place_id = ?", (place_id,)
        ).fetchone()
        return (DateNight(row[0]), row[1]) if row else None
