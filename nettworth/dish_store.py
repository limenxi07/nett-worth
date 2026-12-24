"""Keeps in SQLite what each counted review thought of each dish, without the review's text.

Everything here is internal. Only the dish names chosen by `choose_dishes` are shown or published.
"""

import json
import sqlite3
from collections.abc import Mapping
from pathlib import Path

from nettworth.dishes import Opinion


class DishStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS dish_opinions (place_id TEXT NOT NULL, "
            "review_id TEXT NOT NULL, dish TEXT NOT NULL, opinion TEXT NOT NULL, "
            "PRIMARY KEY (review_id, dish))"
        )
        # Every review read, including those that mention no dish and so have no opinions.
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS dishes_read "
            "(review_id TEXT PRIMARY KEY, place_id TEXT NOT NULL, "
            "made_from TEXT NOT NULL DEFAULT '')"
        )
        columns = [column[1] for column in self._db.execute("PRAGMA table_info(dishes_read)")]
        if "made_from" not in columns:  # a database made when places were read as a whole
            self._db.execute(
                "ALTER TABLE dishes_read ADD COLUMN made_from TEXT NOT NULL DEFAULT ''"
            )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS dish_names "
            "(place_id TEXT PRIMARY KEY, made_from TEXT NOT NULL, names TEXT NOT NULL)"
        )

    def save(
        self,
        place_id: str,
        reviews: Mapping[str, Mapping[str, Opinion]],
        made_from: Mapping[str, str],
    ) -> None:
        """Save these reviews' opinions: review ID to its opinion of each dish.

        What other reviews of the place said is kept, because their text may be deleted.
        `made_from` gives, for each review, a hash of what its opinions were based on.
        """
        with self._db:
            self._db.executemany(
                "DELETE FROM dish_opinions WHERE review_id = ?", [(one,) for one in reviews]
            )
            self._db.executemany(
                "INSERT INTO dish_opinions VALUES (?, ?, ?, ?)",
                [
                    (place_id, review_id, dish, opinion)
                    for review_id, opinions in reviews.items()
                    for dish, opinion in opinions.items()
                ],
            )
            self._db.executemany(
                "INSERT OR REPLACE INTO dishes_read (review_id, place_id, made_from) "
                "VALUES (?, ?, ?)",
                [(one, place_id, made_from.get(one, "")) for one in reviews],
            )

    def opinions(self, place_id: str) -> dict[str, dict[str, Opinion]]:
        """Review ID to its opinion of each dish. Reviews that mention no dish are left out."""
        reviews: dict[str, dict[str, Opinion]] = {}
        rows = self._db.execute(
            "SELECT review_id, dish, opinion FROM dish_opinions WHERE place_id = ? "
            "ORDER BY review_id, dish",
            (place_id,),
        )
        for review_id, dish, opinion in rows:
            reviews.setdefault(review_id, {})[dish] = Opinion(opinion)
        return reviews

    def read(self, place_id: str) -> dict[str, str]:
        """The place's reviews that were read, whether or not they mention a dish: review ID to
        the hash of what its opinions were based on."""
        return dict(
            self._db.execute(
                "SELECT review_id, made_from FROM dishes_read WHERE place_id = ?", (place_id,)
            )
        )

    def save_names(self, place_id: str, made_from: str, names: Mapping[str, str]) -> None:
        """Save each repeated dish name with the name to use instead. The opinions keep the names
        first read, so a wrong merge can be undone. `made_from` is a hash of what was asked."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO dish_names VALUES (?, ?, ?)",
                (place_id, made_from, json.dumps(names, ensure_ascii=False)),
            )

    def names(self, place_id: str) -> dict[str, str]:
        """Each repeated dish name, with the name to use instead."""
        row = self._db.execute(
            "SELECT names FROM dish_names WHERE place_id = ?", (place_id,)
        ).fetchone()
        return dict(json.loads(row[0])) if row else {}

    def names_made_from(self, place_id: str) -> str | None:
        """The hash of what the place's repeated names were based on, or None if never checked."""
        row = self._db.execute(
            "SELECT made_from FROM dish_names WHERE place_id = ?", (place_id,)
        ).fetchone()
        return row[0] if row else None
