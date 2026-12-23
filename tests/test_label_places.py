"""Seam: a whole `make labels` run, with the AI replaced by simple rules."""

import json
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from threading import Lock
from typing import Any

import pytest

from nettworth.ai import AI, AIError
from nettworth.aircon import Aircon, AirconAnswer
from nettworth.label_places import LabelledPlace, label_places
from nettworth.label_store import LabelStore
from nettworth.raw import save_reviews
from nettworth.review_topics import Category, Queue, Topics, Vouchers
from nettworth.reviews import Photo, Review, ReviewStore

SAYS_NOTHING = {
    "aircon": "Unknown", "vouchers": "Unknown", "queues": [], "cuisines": [], "categories": [],
}  # fmt: skip


class FakeAI:
    """Answers by review text and photo ID. Anything it does not know says nothing."""

    def __init__(self, calls_left: int = 99, **answers: Any) -> None:
        self.answers, self.calls_left = answers, calls_left
        self.read: list[str] = []
        self.lock = Lock()  # calls arrive several at a time

    def ask(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        asked = json.loads(text)
        self._use_call([review["text"] for review in asked])
        return {
            "reviews": [
                {"number": r["number"], **SAYS_NOTHING, **self.answers.get(r["text"], {})}
                for r in asked
            ]
        }

    def ask_about_file(self, instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        self._use_call([file.stem])
        return {"aircon": self.answers.get(file.stem, "Unknown")}

    def _use_call(self, read: list[str]) -> None:
        with self.lock:
            if not self.calls_left:
                raise AIError("You've hit your session limit")
            self.calls_left -= 1
            self.read += read


def run(
    folder: Path,
    ai: FakeAI,
    *texts: str,
    photos: tuple[str, ...] = (),
    centre: Aircon | None = None,
    mall: str | None = None,
    model: str = "small",
) -> LabelStore:
    """Label one place with these reviews, the first of which has the photos."""
    reviews = [
        Review(
            f"r{n}", "place-1", "2026-12-01", 4, text, "", None,
            tuple(Photo(photo, None, "") for photo in photos) if n == 0 else (),
        )
        for n, text in enumerate(texts)
    ]  # fmt: skip
    save_reviews(reviews, folder / "raw", "place-1")
    (folder / "raw" / "photos").mkdir(exist_ok=True)
    for photo in photos:
        (folder / "raw" / "photos" / f"{photo}.jpg").write_bytes(b"photo")
    records = ReviewStore(folder / "test.sqlite")
    records.save_reviews(reviews)
    records.save_photos("place-1", reviews[0].photos)
    store = LabelStore(folder / "test.sqlite")
    place = LabelledPlace("place-1", "Test Noodles", centre, mall)
    connected = AI(ai.ask, ai.ask_about_file)
    label_places([place], connected, model, records, store, folder / "raw", date(2026, 12, 24))
    return store


def test_stores_what_each_review_says_and_none_of_its_text(tmp_path: Path) -> None:
    everything = {
        "aircon": "Yes", "vouchers": "Accepted", "queues": ["Lunch"],
        "cuisines": ["Thai"], "categories": ["Coffee"],
    }  # fmt: skip
    store = run(tmp_path, FakeAI(SECRETTEXT=everything), "SECRETTEXT", "Nice")
    assert store.topics("place-1") == {
        "r0": Topics(
            Aircon.YES, Vouchers.ACCEPTED, (Queue.LUNCH,), ("Thai",), (Category.COFFEE,)
        ),
        "r1": Topics(),
    }
    assert b"SECRETTEXT" not in (tmp_path / "test.sqlite").read_bytes()


def test_decides_aircon_from_reviews_and_photos_and_stores_the_evidence_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ai = FakeAI(cold={"aircon": "Yes"}, room="Yes")
    store = run(tmp_path, ai, "cold", "Nice", photos=("room", "food"))
    assert store.answer("place-1") == AirconAnswer(Aircon.YES, reviews=1, photos=1)
    assert store.photo_aircon("place-1") == {"room": Aircon.YES, "food": Aircon.UNKNOWN}
    assert "1 of 1 places have an aircon answer" in capsys.readouterr().out


def test_a_hawker_stall_uses_its_centres_value(tmp_path: Path) -> None:
    ai = FakeAI(cold={"aircon": "Yes"}, room="Yes")
    store = run(tmp_path, ai, "cold", photos=("room",), centre=Aircon.NO)
    assert store.answer("place-1") == AirconAnswer(Aircon.NO, reviews=1, photos=1)


def test_a_place_in_a_mall_with_no_evidence_has_aircon(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI(), "Nice", mall="Big Mall")
    assert store.answer("place-1") == AirconAnswer(Aircon.YES, reviews=0, photos=0)


def test_blank_reviews_are_labelled_without_the_ai(tmp_path: Path) -> None:
    ai = FakeAI()
    assert run(tmp_path, ai, "", " ").topics("place-1") == {"r0": Topics(), "r1": Topics()}
    assert ai.read == []


def test_only_new_or_edited_reviews_and_new_photos_are_read_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), "old", "same", photos=("a",))
    ai = FakeAI()
    run(tmp_path, ai, "edited", "same", photos=("a", "b"))
    assert sorted(ai.read) == ["b", "edited"]


def test_another_model_reads_everything_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), "same", photos=("a",))
    ai = FakeAI()
    run(tmp_path, ai, "same", photos=("a",), model="stronger")
    assert sorted(ai.read) == ["a", "same"]


def test_stopping_at_the_limit_keeps_labels_and_does_not_repeat_them(tmp_path: Path) -> None:
    with pytest.raises(AIError, match="session limit"):
        run(tmp_path, FakeAI(calls_left=1), "one", photos=("a",))
    ai = FakeAI()
    run(tmp_path, ai, "one", photos=("a",))
    assert ai.read == ["a"]
