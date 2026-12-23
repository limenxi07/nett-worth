"""Keeps in SQLite what was read in each photo and website page, and the menu worked out from it.

The readings outlast the photos, so menus can be worked out again after photos are deleted.
"""

import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from nettworth.menus import Charges, Dish, DishType, Kind, Menu, PhotoReading, PricedItem, Stated
from nettworth.place_type import PlaceType
from nettworth.spend import Source, Spend


@dataclass(frozen=True)
class PlaceMenu:
    place_type: PlaceType
    menu: Menu | None  # None means "No menu found"
    spend: Spend | None  # None means "Unknown"
    updated: str


class MenuStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menu_photos (photo_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, date TEXT, made_from TEXT NOT NULL, reading TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menu_pages (place_id TEXT NOT NULL, url TEXT NOT NULL, "
            "position INTEGER NOT NULL, made_from TEXT NOT NULL, reading TEXT NOT NULL, "
            "PRIMARY KEY (place_id, url))"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menus (place_id TEXT PRIMARY KEY, data TEXT NOT NULL)"
        )

    def save_reading(
        self, photo_id: str, place_id: str, date: str | None, made_from: str, reading: PhotoReading
    ) -> None:
        """`made_from` is a hash of the instructions and model that gave this reading."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO menu_photos VALUES (?, ?, ?, ?, ?)",
                (photo_id, place_id, date, made_from, _to_json(asdict(reading))),
            )

    def already_read(self, made_from: str) -> set[str]:
        """The IDs of photos read with these instructions and model."""
        rows = self._db.execute(
            "SELECT photo_id FROM menu_photos WHERE made_from = ?", (made_from,)
        )
        return {photo_id for (photo_id,) in rows}

    def readings(self, place_id: str) -> list[tuple[str | None, PhotoReading]]:
        """(date posted, reading) for each of the place's photos."""
        rows = self._db.execute(
            "SELECT date, reading FROM menu_photos WHERE place_id = ? ORDER BY photo_id",
            (place_id,),
        )
        return [(date, _reading(json.loads(reading))) for date, reading in rows]

    def save_page(
        self, place_id: str, url: str, position: int, made_from: str, reading: PhotoReading
    ) -> None:
        """Like `save_reading`. `made_from` also covers the page's content, which can change."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO menu_pages VALUES (?, ?, ?, ?, ?)",
                (place_id, url, position, made_from, _to_json(asdict(reading))),
            )

    def pages_read(self, place_id: str) -> dict[str, str]:
        """For each website page read for this place, the hash of what its reading came from."""
        rows = self._db.execute(
            "SELECT url, made_from FROM menu_pages WHERE place_id = ?", (place_id,)
        )
        return dict(rows)

    def forget_pages(self, place_id: str, urls: Iterable[str]) -> None:
        """Drop pages that are no longer on the website, such as last month's menu."""
        with self._db:
            self._db.executemany(
                "DELETE FROM menu_pages WHERE place_id = ? AND url = ?",
                [(place_id, url) for url in urls],
            )

    def page_readings(self, place_id: str) -> list[PhotoReading]:
        """The place's website pages, in the order the website links them."""
        rows = self._db.execute(
            "SELECT reading FROM menu_pages WHERE place_id = ? ORDER BY position", (place_id,)
        )
        return [_reading(json.loads(reading)) for (reading,) in rows]

    def save_menu(self, place_id: str, saved: PlaceMenu) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO menus VALUES (?, ?)", (place_id, _to_json(asdict(saved)))
            )

    def menu(self, place_id: str) -> PlaceMenu | None:
        """What was last worked out for this place, or None if it never was."""
        row = self._db.execute("SELECT data FROM menus WHERE place_id = ?", (place_id,)).fetchone()
        if not row:
            return None
        data = json.loads(row[0])
        menu, spend = data["menu"], data["spend"]
        return PlaceMenu(
            place_type=PlaceType(data["place_type"]),
            menu=menu and _menu(menu),
            spend=spend and _spend(spend),
            updated=data["updated"],
        )


def _to_json(data: Mapping[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)  # prices are stored as exact text


def _reading(data: Mapping[str, Any]) -> PhotoReading:
    percent = data["service_percent"]
    return PhotoReading(
        items=tuple(
            PricedItem(item["name"], DishType(item["type"]), _kinds(item), Decimal(item["price"]))
            for item in data["items"]
        ),
        stated=Stated(data["stated"]),
        service_percent=None if percent is None else Decimal(percent),
        promotion=data.get("promotion", False),  # older readings do not have it
    )


def _menu(data: Mapping[str, Any]) -> Menu:
    return Menu(
        dishes=tuple(_dish(dish) for dish in data["dishes"]),
        charges=Charges(data["charges"]),
        photo_posted=data["photo_posted"],
        website=data["website"],
        promotions=tuple(_dish(dish) for dish in data.get("promotions", [])),
    )


def _dish(data: Mapping[str, Any]) -> Dish:
    without = data["nett_without_charges"]
    return Dish(
        name=data["name"],
        type=DishType(data["type"]),
        kinds=_kinds(data),
        printed=Decimal(data["printed"]),
        nett=Decimal(data["nett"]),
        nett_without_charges=Decimal(without) if without else None,
    )


def _spend(data: Mapping[str, Any]) -> Spend:
    return Spend(
        **{**data, "exact": Decimal(data["exact"]), "source": Source(data["source"])}
    )


def _kinds(data: Mapping[str, Any]) -> tuple[Kind, ...]:
    return tuple(Kind(kind) for kind in data["kinds"])
