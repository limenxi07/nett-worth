"""Seam 15: a whole `make menus` run, with the AI replaced by set answers for each photo."""

import json
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from pathlib import Path
from threading import Lock
from typing import Any

import pytest

from nettworth.ai import AIError
from nettworth.menu_store import MenuStore
from nettworth.menus import Kind, Rates
from nettworth.place_type import PlaceType
from nettworth.raw import save_reviews
from nettworth.read_menus import TrialPlace, read_menus
from nettworth.reviews import Photo, Review

RATES = Rates(Decimal("0.10"), Decimal("0.09"))
NOTHING: dict[str, Any] = {"items": [], "charges": "nothing", "service_charge_percent": None}


def item(name: str, price: float, kind: str = "Main", kinds: tuple[str, ...] = ()) -> Any:
    return {"name": name, "type": kind, "kinds": list(kinds), "price": price}


MENU = {
    **NOTHING,
    "items": [
        item("Laksa", 10), item("Satay", 8.5), item("Mee Siam", 6),
        item("Iced Matcha", 5, "Drink", ("matcha",)), item("Chendol", 4, "Dessert"),
    ],
}  # fmt: skip


class FakeAI:
    """Answers by photo ID. Photos it does not know show no menu. Can run out of calls."""

    def __init__(self, answers: Mapping[str, Any], calls_left: int = 99) -> None:
        self.answers, self.calls_left = answers, calls_left
        self.read: list[str] = []
        self.lock = Lock()

    def __call__(self, instructions: str, photo: Path, schema: Mapping[str, Any]) -> Any:
        with self.lock:
            if not self.calls_left:
                raise AIError("You've hit your session limit · resets 3pm")
            self.calls_left -= 1
            self.read.append(photo.stem)
        return self.answers.get(photo.stem, NOTHING)


def run(folder: Path, ai: FakeAI, *photo_ids: str, model: str = "small") -> MenuStore:
    """Read the photos of one cafe, plus a hawker place that has none."""
    raw = folder / "raw"
    (raw / "photos").mkdir(parents=True, exist_ok=True)
    photos = tuple(Photo(photo_id, "2026-12-01", "link") for photo_id in photo_ids)
    for photo_id in photo_ids:
        (raw / "photos" / f"{photo_id}.jpg").write_bytes(b"jpeg")
    save_reviews([Review("r", "cafe", "2026-12-01", 4, "", "", None, photos)], raw, "cafe")
    store = MenuStore(folder / "test.sqlite")
    places = [
        TrialPlace("cafe", "Test Cafe", PlaceType.CAFE, ""),
        TrialPlace("stall", "Test Stall", PlaceType.HAWKER, ""),
    ]
    read_menus(places, ai, model, RATES, store, raw, date(2026, 12, 23))
    return store


def test_prints_each_menu_and_how_many_are_readable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI({"menu": MENU}), "menu", "cake")
    printed = capsys.readouterr().out
    assert "2 AI calls" in printed
    assert "$11.99 est." in printed and "Laksa" in printed
    assert "$10–20 est." in printed and "From menu" in printed  # 8.50 + 5.00, with charges
    assert "Test Stall" in printed and "No menu found" in printed
    assert "1 of 2 places have a readable menu" in printed


def test_stores_every_dish_and_the_spend(tmp_path: Path) -> None:
    saved = run(tmp_path, FakeAI({"menu": MENU}), "menu").menu("cafe")
    assert saved and saved.menu and saved.spend
    laksa, *_, matcha, chendol = saved.menu.dishes
    assert (laksa.printed, laksa.nett, laksa.nett_without_charges) == (
        Decimal("10.00"), Decimal("11.99"), Decimal("10.00"),
    )  # fmt: skip
    assert matcha.kinds == (Kind.MATCHA,)
    assert chendol.kinds == (Kind.DESSERT,)  # every dessert is marked, even if the AI does not
    assert (saved.spend.exact, saved.spend.band) == (Decimal("16.19"), "$10–20")
    assert (saved.place_type, saved.updated) == (PlaceType.CAFE, "2026-12-23")


def test_a_place_with_no_menu_is_stored_as_having_none(tmp_path: Path) -> None:
    saved = run(tmp_path, FakeAI({})).menu("stall")
    assert saved and saved.menu is None and saved.spend is None


def test_stopping_at_the_limit_keeps_readings_and_does_not_repeat_them(tmp_path: Path) -> None:
    photos = [f"p{n}" for n in range(12)]
    first, second = FakeAI({}, calls_left=5), FakeAI({"p11": MENU})
    with pytest.raises(AIError, match="resets 3pm"):
        run(tmp_path, first, *photos)
    run(tmp_path, second, *photos)
    assert (len(first.read), len(second.read)) == (5, 7)
    assert sorted(first.read + second.read) == sorted(photos)


def test_changing_the_model_reads_photos_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({}), "menu")
    ai = FakeAI({"menu": MENU})
    store = run(tmp_path, ai, "menu", model="stronger")
    assert ai.read == ["menu"]
    saved = store.menu("cafe")
    assert saved and saved.menu


def test_menus_survive_after_the_photos_are_deleted(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"menu": MENU}), "menu")
    (tmp_path / "raw" / "photos" / "menu.jpg").unlink()
    (tmp_path / "raw" / "reviews" / "cafe.jsonl").unlink()
    ai = FakeAI({})
    store = MenuStore(tmp_path / "test.sqlite")
    cafe = TrialPlace("cafe", "Test Cafe", PlaceType.CAFE, "")
    read_menus([cafe], ai, "small", RATES, store, tmp_path / "raw", date(2027, 1, 5))
    saved = store.menu("cafe")
    assert ai.read == [] and saved and saved.menu and len(saved.menu.dishes) == 5


@pytest.mark.parametrize("price", [0, -5])
def test_an_item_without_a_real_price_is_left_out(tmp_path: Path, price: float) -> None:
    answer = {**MENU, "items": [*MENU["items"], item("Free Water", price, "Drink")]}
    saved = run(tmp_path, FakeAI({"menu": answer}), "menu").menu("cafe")
    assert saved and saved.menu
    assert "Free Water" not in json.dumps([dish.name for dish in saved.menu.dishes])
