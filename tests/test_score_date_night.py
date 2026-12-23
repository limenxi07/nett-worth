"""Seam: a whole `make date-night` run, with the AI replaced by scores given for each photo ID."""

from collections.abc import Mapping
from datetime import date, timedelta
from pathlib import Path
from threading import Lock
from typing import Any

import pytest

from nettworth.ai import AIError
from nettworth.date_night import DateNight, DateNightAnswer, PhotoScore
from nettworth.date_night_store import DateNightStore
from nettworth.place_type import PlaceType
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Photo, Review
from nettworth.score_date_night import ScoredPlace, score_places

FOOD = None


class FakeAI:
    """Gives each photo one score for all four qualities, or says it does not show the place."""

    def __init__(self, scores: Mapping[str, int | None], calls_left: int = 99) -> None:
        self.scores, self.calls_left = scores, calls_left
        self.read: list[str] = []
        self.lock = Lock()  # calls arrive several at a time

    def ask_about_file(self, instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        with self.lock:
            if not self.calls_left:
                raise AIError("You've hit your session limit")
            self.calls_left -= 1
            self.read.append(file.stem)
        score = self.scores[file.stem]
        qualities = ("lighting", "decor", "comfort", "tidiness")
        return {"shows_place": score is not None, **dict.fromkeys(qualities, score or 1)}


def run(
    folder: Path,
    ai: FakeAI,
    kind: PlaceType = PlaceType.RESTAURANT,
    model: str = "small",
    texts: tuple[str, ...] = ("Nice",),
) -> DateNightStore:
    """Score one place with these reviews, newest first. The newest has every photo."""
    photos = tuple(Photo(photo_id, None, "") for photo_id in ai.scores)
    newest = date(2026, 12, 1)
    reviews = [
        Review(
            f"r{n}", "place-1", (newest - timedelta(days=n)).isoformat(), 4, text, "", None,
            photos if n == 0 else (),
        )
        for n, text in enumerate(texts)
    ]  # fmt: skip
    save_reviews(reviews, folder / "raw", "place-1")
    (folder / "raw" / "photos").mkdir(exist_ok=True)
    for photo_id in ai.scores:
        (folder / "raw" / "photos" / f"{photo_id}.jpg").write_bytes(b"photo")
    store = DateNightStore(folder / "test.sqlite")
    place = ScoredPlace("place-1", "Test Noodles", kind)
    score_places([place], ai.ask_about_file, model, store, folder / "raw", date(2026, 12, 24))
    return store


def test_only_photos_that_show_the_place_count(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI({"a": 5, "b": 4, "c": 3, "food": FOOD}))
    assert store.answer("place-1") == DateNightAnswer(DateNight.YES, 4.0, photos=3, reviews=0)
    assert store.photo_scores("place-1") == {
        "a": PhotoScore(5, 5, 5, 5),
        "b": PhotoScore(4, 4, 4, 4),
        "c": PhotoScore(3, 3, 3, 3),
        "food": None,
    }


def test_too_few_photos_of_the_place_is_stored_as_not_assessed(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI({"a": 5, "b": 5, "food": FOOD}))
    assert store.answer("place-1") == DateNightAnswer(DateNight.NOT_ASSESSED, None, 2, 0)


def test_hawker_places_are_not_assessed_and_use_no_ai(tmp_path: Path) -> None:
    ai = FakeAI({"a": 5, "b": 5, "c": 5})
    store = run(tmp_path, ai, PlaceType.HAWKER)
    assert store.answer("place-1") == DateNightAnswer(DateNight.NOT_ASSESSED, None, 0, 0)
    assert ai.read == []


def test_a_place_that_becomes_hawker_loses_its_tag(tmp_path: Path) -> None:
    scores = {"a": 5, "b": 5, "c": 5}
    run(tmp_path, FakeAI(scores))
    found = run(tmp_path, FakeAI(scores), PlaceType.HAWKER).answer("place-1")
    assert found and found.answer is DateNight.NOT_ASSESSED


def test_only_new_photos_are_scored_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"a": 5, "food": FOOD}))
    ai = FakeAI({"a": 5, "food": FOOD, "b": 4})
    run(tmp_path, ai)
    assert ai.read == ["b"]


def test_another_model_scores_everything_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"a": 5}))
    ai = FakeAI({"a": 5})
    run(tmp_path, ai, model="stronger")
    assert ai.read == ["a"]


def test_scores_outlast_the_photos_when_a_newer_model_comes_out(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"a": 5, "b": 5, "c": 5}))
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    store = DateNightStore(tmp_path / "test.sqlite")
    place = ScoredPlace("place-1", "Test Noodles", PlaceType.RESTAURANT)
    ask = FakeAI({}).ask_about_file
    score_places([place], ask, "newer", store, tmp_path / "raw", date(2026, 12, 25))
    assert store.answer("place-1") == DateNightAnswer(DateNight.YES, 5.0, photos=3, reviews=0)


def test_reviews_can_give_the_tag_and_their_text_is_not_stored(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI({"food": FOOD}), texts=("Romantic SECRETTEXT", "Our anniversary"))
    assert store.answer("place-1") == DateNightAnswer(DateNight.YES, None, photos=0, reviews=2)
    assert b"SECRETTEXT" not in (tmp_path / "test.sqlite").read_bytes()


def test_only_the_newest_60_reviews_count(tmp_path: Path) -> None:
    texts = ("Romantic", *["Nice"] * 59, "Romantic")  # newest first
    found = run(tmp_path, FakeAI({}), texts=texts).answer("place-1")
    assert found and found.reviews == 1


def test_reviews_do_not_give_a_hawker_place_the_tag(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI({}), PlaceType.HAWKER, texts=("Romantic", "Romantic"))
    found = store.answer("place-1")
    assert found and found.answer is DateNight.NOT_ASSESSED


def test_stopping_at_the_limit_keeps_scores_and_does_not_repeat_them(tmp_path: Path) -> None:
    scores = {"a": 5, "b": 5}
    first = FakeAI(scores, calls_left=1)
    with pytest.raises(AIError, match="session limit"):
        run(tmp_path, first)
    second = FakeAI(scores)
    run(tmp_path, second)
    assert sorted(first.read + second.read) == ["a", "b"]
