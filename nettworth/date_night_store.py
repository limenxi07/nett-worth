"""Keeps in SQLite each photo's scores, and the date night answer worked out from them.

All of it is internal. Only whether a place has the tag is ever shown (spec 6.14). The scores
outlast the photos.
"""

import sqlite3
from dataclasses import astuple
from pathlib import Path

from nettworth.date_night import DateNight, DateNightAnswer, PhotoScore


class DateNightStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        # The four scores are empty if the photo does not show the place itself.
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS photo_date_night (photo_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, lighting INTEGER, decor INTEGER, comfort INTEGER, "
            "tidiness INTEGER, made_from TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS place_date_night (place_id TEXT PRIMARY KEY, "
            "answer TEXT NOT NULL, score REAL, photos INTEGER NOT NULL, updated TEXT NOT NULL)"
        )

    def save_photo(
        self, photo_id: str, place_id: str, score: PhotoScore | None, made_from: str
    ) -> None:
        points = astuple(score) if score else (None, None, None, None)
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO photo_date_night VALUES (?, ?, ?, ?, ?, ?, ?)",
                (photo_id, place_id, *points, made_from),
            )

    def photos_scored(self, made_from: str) -> set[str]:
        """The IDs of photos scored with these instructions and this model."""
        rows = self._db.execute(
            "SELECT photo_id FROM photo_date_night WHERE made_from = ?", (made_from,)
        )
        return {photo_id for (photo_id,) in rows}

    def photo_scores(self, place_id: str, made_from: str) -> dict[str, PhotoScore | None]:
        """The place's photos scored with these instructions and this model, by ID.

        None means a photo does not show the place itself. Scores from other instructions or
        models are left out, because an average that mixed them would mean nothing.
        """
        rows = self._db.execute(
            "SELECT photo_id, lighting, decor, comfort, tidiness FROM photo_date_night "
            "WHERE place_id = ? AND made_from = ? ORDER BY photo_id",
            (place_id, made_from),
        )
        return {
            photo_id: None if points[0] is None else PhotoScore(*points)
            for photo_id, *points in rows
        }

    def save_answer(self, place_id: str, found: DateNightAnswer, updated: str) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO place_date_night VALUES (?, ?, ?, ?, ?)",
                (place_id, found.answer, found.score, found.photos, updated),
            )

    def answer(self, place_id: str) -> DateNightAnswer | None:
        """What was last worked out for this place, or None if it never was."""
        row = self._db.execute(
            "SELECT answer, score, photos FROM place_date_night WHERE place_id = ?", (place_id,)
        ).fetchone()
        return DateNightAnswer(DateNight(row[0]), row[1], row[2]) if row else None
