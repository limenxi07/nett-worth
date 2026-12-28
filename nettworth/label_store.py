"""Keeps in SQLite what each review and photo says, and the aircon answer worked out from them.

The labels outlast the raw files. They hold no review text or photos.
"""

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path

from nettworth.aircon import Aircon, AirconAnswer
from nettworth.review_topics import Topics, to_topics


class LabelStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS review_topics (review_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, topics TEXT NOT NULL, made_from TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS photo_aircon (photo_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, aircon TEXT NOT NULL, made_from TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS place_aircon (place_id TEXT PRIMARY KEY, "
            "answer TEXT NOT NULL, reviews INTEGER NOT NULL, photos INTEGER NOT NULL, "
            "updated TEXT NOT NULL)"
        )

    def save_topics(self, rows: Iterable[tuple[str, str, Topics, str]]) -> None:
        """Save (review ID, place ID, topics, made from) for each review."""
        with self._db:
            self._db.executemany(
                "INSERT OR REPLACE INTO review_topics VALUES (?, ?, ?, ?)",
                [
                    (review_id, place_id, json.dumps(asdict(topics), ensure_ascii=False), made_from)
                    for review_id, place_id, topics, made_from in rows
                ],
            )

    def topics_made_from(self) -> dict[str, tuple[str, str]]:
        """For each review read, its place and the hash of what its topics were based on."""
        rows = self._db.execute("SELECT review_id, place_id, made_from FROM review_topics")
        return {review_id: (place_id, made_from) for review_id, place_id, made_from in rows}

    def topics(self, place_id: str) -> dict[str, Topics]:
        """What each of the place's reviews says, by review ID."""
        rows = self._db.execute(
            "SELECT review_id, topics FROM review_topics WHERE place_id = ? ORDER BY review_id",
            (place_id,),
        )
        return {review_id: to_topics(json.loads(topics)) for review_id, topics in rows}

    def save_photo(self, photo_id: str, place_id: str, aircon: Aircon, made_from: str) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO photo_aircon VALUES (?, ?, ?, ?)",
                (photo_id, place_id, aircon, made_from),
            )

    def photos_judged(self, made_from: str) -> set[tuple[str, str]]:
        """(photo ID, place ID) of photos judged with these instructions and this model."""
        return set(
            self._db.execute(
                "SELECT photo_id, place_id FROM photo_aircon WHERE made_from = ?", (made_from,)
            )
        )

    def photo_aircon(self, place_id: str) -> dict[str, Aircon]:
        """What each of the place's photos shows, by photo ID."""
        rows = self._db.execute(
            "SELECT photo_id, aircon FROM photo_aircon WHERE place_id = ? ORDER BY photo_id",
            (place_id,),
        )
        return {photo_id: Aircon(aircon) for photo_id, aircon in rows}

    def save_answer(self, place_id: str, found: AirconAnswer, updated: str) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO place_aircon VALUES (?, ?, ?, ?, ?)",
                (place_id, found.answer, found.reviews, found.photos, updated),
            )

    def answer(self, place_id: str) -> tuple[AirconAnswer, str] | None:
        """What was last worked out for this place and the date, or None if it never was."""
        row = self._db.execute(
            "SELECT answer, reviews, photos, updated FROM place_aircon WHERE place_id = ?",
            (place_id,),
        ).fetchone()
        return (AirconAnswer(Aircon(row[0]), row[1], row[2]), row[3]) if row else None
