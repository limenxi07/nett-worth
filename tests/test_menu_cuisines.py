"""Seam: stored menus in, stored cuisines out, with the AI replaced by a set answer."""

import json
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nettworth.menu_cuisines import read_menu_cuisines
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import Charges, Dish, DishType, Menu
from nettworth.place_type import PlaceType


class FakeAI:
    def __init__(self, *cuisines: str) -> None:
        self.cuisines = list(cuisines)
        self.asked: list[Any] = []

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        self.asked.append(json.loads(text))
        return {"cuisines": self.cuisines}


@pytest.fixture
def store(tmp_path: Path) -> MenuStore:
    return MenuStore(tmp_path / "test.sqlite")


def save(store: MenuStore, *names: str) -> None:
    dishes = tuple(
        Dish(name, DishType.MAIN, (), Decimal(5), Decimal(5), None) for name in names
    )
    menu = Menu(dishes, Charges.ASSUMED_NETT, None, None) if names else None
    store.save_menu("stall", PlaceMenu(PlaceType.HAWKER, menu, None, "2026-12-24"))


def test_asks_with_dish_names_only_and_stores_the_answer(store: MenuStore) -> None:
    save(store, "Rojak", "Popiah")
    ai = FakeAI("Singaporean")
    read_menu_cuisines(["stall", "no-menu-yet"], ai, "large", store)
    assert ai.asked == [["Popiah", "Rojak"]]
    assert store.cuisines("stall") == ("Singaporean",)
    assert store.cuisines("no-menu-yet") == ()


def test_asks_again_only_if_the_dish_names_or_model_change(store: MenuStore) -> None:
    save(store, "Rojak")
    read_menu_cuisines(["stall"], FakeAI(), "large", store)
    same, new_dish, new_model = FakeAI(), FakeAI(), FakeAI()
    read_menu_cuisines(["stall"], same, "large", store)
    save(store, "Rojak", "Satay")
    read_menu_cuisines(["stall"], new_dish, "large", store)
    read_menu_cuisines(["stall"], new_model, "larger", store)
    assert [len(ai.asked) for ai in (same, new_dish, new_model)] == [0, 1, 1]


def test_keeps_two_cuisines_at_most_and_none_once_the_menu_is_gone(store: MenuStore) -> None:
    save(store, "Pizza")
    read_menu_cuisines(["stall"], FakeAI("Italian", "French", "Thai"), "large", store)
    assert store.cuisines("stall") == ("Italian", "French")
    save(store)
    assert store.cuisines("stall") == ()
