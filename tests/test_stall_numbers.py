"""Seam: photos of stalls in, their numbers out, with the AI replaced by set answers."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from nettworth.raw import save_reviews
from nettworth.reviews import Photo, Review
from nettworth.stall_numbers import StallNumberStore, read_stall_numbers


class FakeAI:
    """Answers by photo ID."""

    def __init__(self, **numbers: str | None) -> None:
        self.numbers = numbers
        self.asked: list[str] = []

    def __call__(self, instructions: str, photo: Path, schema: Mapping[str, Any]) -> Any:
        assert instructions.endswith("Heng Heng Chicken Rice")
        self.asked.append(photo.stem)
        return {"number": self.numbers[photo.stem]}


def run(folder: Path, ai: FakeAI, model: str = "small") -> StallNumberStore:
    raw, store = folder / "raw", StallNumberStore(folder / "test.sqlite")
    (raw / "photos").mkdir(parents=True, exist_ok=True)
    for name in ai.numbers:
        (raw / "photos" / f"{name}.jpg").write_bytes(b"photo")
    photos = tuple(Photo(name, None, "") for name in ai.numbers)
    save_reviews([Review("r", "stall", "2027-01-01", 4, "", "", None, photos)], raw, "stall")
    read_stall_numbers({"stall": "Heng Heng Chicken Rice"}, ai, model, store, raw)
    return store


@pytest.mark.parametrize(
    ("written", "number"),
    [
        ("#01-23", "#01-23"), ("01-23", "#01-23"), ("01-7", "#01-07"), ("#01 - 23a", "#01-23A"),
        ("Stall 25", "Stall 25"), ("STALL 05", "Stall 5"),
        ("25", None), ("6225 1234", None), (None, None),
    ],
)  # fmt: skip
def test_a_number_on_the_sign_is_stored_in_one_form(
    tmp_path: Path, written: str | None, number: str | None
) -> None:
    assert run(tmp_path, FakeAI(a=written)).number("stall") == number


def test_photos_that_disagree_use_the_commoner_number_or_none(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI(a="#01-23", b="01-23", c="#01-28", d=None))
    assert store.number("stall") == "#01-23"
    assert run(tmp_path / "level", FakeAI(a="#01-23", b="#01-28")).number("stall") is None


def test_a_photo_is_not_looked_at_twice(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(a="#01-23"))
    run(tmp_path, again := FakeAI(a="#01-23"))
    run(tmp_path, other_model := FakeAI(a="#01-23"), model="large")
    assert (again.asked, other_model.asked) == ([], ["a"])
