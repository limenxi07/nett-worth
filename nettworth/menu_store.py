"""Keeps in SQLite what was read in each photo and website page, and the menu worked out from it.

The readings outlast the photos, so menus can be worked out again after photos are deleted.
"""

import json
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from nettworth.menus import (
    Charges,
    Dish,
    DishType,
    Kind,
    Menu,
    PhotoReading,
    PricedItem,
    Promotion,
    Stated,
)
from nettworth.place_type import PlaceType
from nettworth.spend import Source, Spend


@dataclass(frozen=True)
class PlaceMenu:
    place_type: PlaceType
    menu: Menu | None  # None means "No menu found"
    spend: Spend | None  # None means "Unknown"
    updated: str  # when it was worked out or, for a website menu, when its pages were last opened


class MenuStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menu_photos (photo_id TEXT PRIMARY KEY, "
            "place_id TEXT NOT NULL, date TEXT, made_from TEXT NOT NULL, reading TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS photo_prices (photo_id TEXT PRIMARY KEY, "
            "shows_price INTEGER NOT NULL, made_from TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menu_pages (place_id TEXT NOT NULL, url TEXT NOT NULL, "
            "position INTEGER NOT NULL, made_from TEXT NOT NULL, reading TEXT NOT NULL, "
            "updated TEXT, opened TEXT, PRIMARY KEY (place_id, url))"
        )
        columns = [column[1] for column in self._db.execute("PRAGMA table_info(menu_pages)")]
        if "updated" not in columns:  # a database made before pages had dates
            self._db.execute("ALTER TABLE menu_pages ADD COLUMN updated TEXT")
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menus (place_id TEXT PRIMARY KEY, data TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menu_names "
            "(place_id TEXT PRIMARY KEY, made_from TEXT NOT NULL, names TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS menu_cuisines "
            "(place_id TEXT PRIMARY KEY, made_from TEXT NOT NULL, cuisines TEXT NOT NULL)"
        )
        if "opened" not in columns:  # a database made before this was kept
            self._db.execute("ALTER TABLE menu_pages ADD COLUMN opened TEXT")
            with self._db:  # until then, a menu's date was the day its pages were last opened
                self._db.execute(
                    "UPDATE menu_pages SET opened = (SELECT json_extract(data, '$.updated') "
                    "FROM menus WHERE menus.place_id = menu_pages.place_id)"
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

    def already_read(self, made_from: str) -> set[tuple[str, str]]:
        """(photo ID, place ID) of photos read with these instructions and model."""
        return set(
            self._db.execute(
                "SELECT photo_id, place_id FROM menu_photos WHERE made_from = ?", (made_from,)
            )
        )

    def readings(self, place_id: str) -> list[tuple[str | None, PhotoReading]]:
        """(date posted, reading) for each of the place's photos."""
        return [(date, reading) for _, date, reading in self.photos_read(place_id)]

    def photos_read(self, place_id: str) -> list[tuple[str, str | None, PhotoReading]]:
        """(photo ID, date posted, reading) for each of the place's photos."""
        rows = self._db.execute(
            "SELECT photo_id, date, reading FROM menu_photos WHERE place_id = ? ORDER BY photo_id",
            (place_id,),
        )
        return [(one, date, _reading(json.loads(reading))) for one, date, reading in rows]

    def save_price_check(self, photo_id: str, shows_price: bool, made_from: str) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO photo_prices VALUES (?, ?, ?)",
                (photo_id, shows_price, made_from),
            )

    def price_checks(self, made_from: str) -> dict[str, bool]:
        """Whether each photo checked with these instructions and model shows a price."""
        rows = self._db.execute(
            "SELECT photo_id, shows_price FROM photo_prices WHERE made_from = ?", (made_from,)
        )
        return {photo_id: bool(shows) for photo_id, shows in rows}

    def save_page(
        self, place_id: str, url: str, position: int, made_from: str, reading: PhotoReading
    ) -> None:
        """Like `save_reading`. `made_from` also covers the page's content, which can change.
        Its dates are saved by `date_page`."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO menu_pages (place_id, url, position, made_from, reading) "
                "VALUES (?, ?, ?, ?, ?)",
                (place_id, url, position, made_from, _to_json(asdict(reading))),
            )

    def date_page(self, place_id: str, url: str, updated: str | None, opened: str) -> None:
        """Save when the website last changed this page and when it was last opened, even if it did
        not need reading again."""
        with self._db:
            self._db.execute(
                "UPDATE menu_pages SET updated = ?, opened = ? WHERE place_id = ? AND url = ?",
                (updated, opened, place_id, url),
            )

    def pages_opened(self, place_id: str) -> str | None:
        """The date since which none of the place's website pages has failed to open.

        If a page cannot be opened, its last reading is kept, so the menu is as old as that page.
        """
        query = "SELECT min(opened) FROM menu_pages WHERE place_id = ?"
        opened: str | None = self._db.execute(query, (place_id,)).fetchone()[0]
        return opened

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

    def page_readings(self, place_id: str) -> list[tuple[str | None, PhotoReading]]:
        """(date last changed, reading) for each of the place's website pages, as linked."""
        rows = self._db.execute(
            "SELECT updated, reading FROM menu_pages WHERE place_id = ? ORDER BY position",
            (place_id,),
        )
        return [(updated, _reading(json.loads(reading))) for updated, reading in rows]

    def page_links(self, place_id: str) -> list[tuple[str, PhotoReading]]:
        """(address, reading) for each of the place's website pages, as linked."""
        rows = self._db.execute(
            "SELECT url, reading FROM menu_pages WHERE place_id = ? ORDER BY position",
            (place_id,),
        )
        return [(url, _reading(json.loads(reading))) for url, reading in rows]

    def save_names(self, place_id: str, made_from: str, names: Mapping[str, str]) -> None:
        """Save each repeated dish name with the name to use instead. The readings keep the names
        first read, so a wrong join can be undone. `made_from` is a hash of what was asked."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO menu_names VALUES (?, ?, ?)",
                (place_id, made_from, _to_json(names)),
            )

    def names(self, place_id: str) -> tuple[str | None, dict[str, str]]:
        """What was last saved for this place: its hash, and the names to use for repeats."""
        row = self._db.execute(
            "SELECT made_from, names FROM menu_names WHERE place_id = ?", (place_id,)
        ).fetchone()
        return (row[0], json.loads(row[1])) if row else (None, {})

    def save_cuisines(self, place_id: str, made_from: str, cuisines: Sequence[str]) -> None:
        """Save the cuisines this place's menu shows. `made_from` is a hash of what was asked."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO menu_cuisines VALUES (?, ?, ?)",
                (place_id, made_from, json.dumps(cuisines, ensure_ascii=False)),
            )

    def cuisines(self, place_id: str) -> tuple[str, ...]:
        """The cuisines the place's current menu shows, or none if it was never asked about."""
        saved = self.menu(place_id)
        row = self._db.execute(
            "SELECT cuisines FROM menu_cuisines WHERE place_id = ?", (place_id,)
        ).fetchone()
        return tuple(json.loads(row[0])) if row and saved and saved.menu else ()

    def cuisines_made_from(self, place_id: str) -> str | None:
        row = self._db.execute(
            "SELECT made_from FROM menu_cuisines WHERE place_id = ?", (place_id,)
        ).fetchone()
        return row[0] if row else None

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
            PricedItem(
                name=item["name"],
                type=DishType(item["type"]),
                kinds=_kinds(item),
                price=Decimal(item["price"]),
                description=item.get("description"),  # older readings do not have it
            )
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
        promotions=tuple(
            Promotion(_dish(found["dish"]), found["posted"]) for found in data["promotions"]
        ),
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
        description=data.get("description"),
    )


def _spend(data: Mapping[str, Any]) -> Spend:
    return Spend(
        **{**data, "exact": Decimal(data["exact"]), "source": Source(data["source"])}
    )


def _kinds(data: Mapping[str, Any]) -> tuple[Kind, ...]:
    return tuple(Kind(kind) for kind in data["kinds"])
