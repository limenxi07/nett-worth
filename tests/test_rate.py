"""Seam 10: a whole `make ratings` run, with the AI replaced by simple rules."""

import json
from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from pathlib import Path
from threading import Barrier, Lock
from typing import Any

import pytest

from nettworth.ai import AIError, Ask
from nettworth.rate import rate
from nettworth.raw import save_reviews
from nettworth.reviews import Review, ReviewStore

PLACES = {"place-1": "Test Noodles", "place-2": "Quiet Cafe"}
TODAY = date(2026, 12, 23)
LONG = "The noodles were springy and hot"


def review(review_id: str, text: str = LONG, **changes: object) -> Review:
    base = Review(review_id, "place-1", "2026-12-20", 4, text, "", None, ())
    return replace(base, **changes)  # type: ignore[arg-type]


class FakeAI:
    """Calls "gift" a freebie and "laksa" a detail. Can run out, or skip a review."""

    def __init__(self, calls_left: int = 99, skips: int | None = None) -> None:
        self.calls_left, self.skips = calls_left, skips
        self.read: list[str] = []
        self.lock = Lock()  # calls arrive several at a time

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        with self.lock:
            if not self.calls_left:
                raise AIError("You've hit your session limit · resets 3pm")
            self.calls_left -= 1
        asked = json.loads(text)
        self.read += [item["text"] for item in asked]
        return {
            "reviews": [
                {
                    "number": item["number"],
                    "freebie": "gift" in item["text"].lower(),
                    "specific_detail": "laksa" in item["text"].lower(),
                }
                for item in asked
                if item["number"] != self.skips
            ]
        }


def run(folder: Path, ai: Ask, *reviews: Review, model: str = "small") -> ReviewStore:
    """Store these reviews as `make reviews` would, then rate every place."""
    store = ReviewStore(folder / "test.sqlite")
    if reviews:
        save_reviews(list(reviews), folder / "raw", "place-1")
        store.save_reviews(reviews)
    rate(PLACES, ai, model, store, folder / "raw", TODAY)
    return store


def test_prints_the_rating_of_every_place_and_how_many_have_enough(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *(review(f"r{n}") for n in range(20)))
    printed = capsys.readouterr().out
    assert "4.0" in printed and "20 counted" in printed and "Test Noodles" in printed
    assert "Not enough data" in printed and "Quiet Cafe" in printed
    assert "1 of 2 places have 20 or more counted reviews" in printed


def test_stores_a_label_for_each_review_and_none_of_its_text(tmp_path: Path) -> None:
    store = run(
        tmp_path,
        FakeAI(),
        review("a", "Nice!"),
        review("b", "Laksa too salty"),
        review("c", ""),
        review("d", "Free GIFT-TEXT for a review"),
        review("e", "很好吃的面我很喜欢", translation="Very delicious noodles, I love it"),
        review("f", "这个地方真的很好", translation="Good place"),
    )
    labels = [str(labelled.label) for labelled in store.labelled("place-1")]
    assert labels == ["low-detail", "counted", "blank", "freebie", "counted", "low-detail"]
    database = (tmp_path / "test.sqlite").read_bytes()
    assert b"low-detail" in database
    assert b"GIFT-TEXT" not in database and b"Laksa" not in database


def test_blank_reviews_are_not_sent_to_the_ai_and_others_are_sent_in_english(
    tmp_path: Path,
) -> None:
    ai = FakeAI()
    run(tmp_path, ai, review("a", ""), review("b", "好吃", translation="Tasty"))
    assert ai.read == ["Tasty"]


def test_says_how_many_calls_it_will_make_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(AIError):
        run(tmp_path, FakeAI(calls_left=0), *(review(f"r{n}") for n in range(41)))
    assert "3 AI calls to label 41 reviews" in capsys.readouterr().out


def test_stopping_at_the_limit_keeps_labels_and_does_not_repeat_them(tmp_path: Path) -> None:
    texts = [f"{LONG} {n}" for n in range(41)]
    reviews = [review(f"r{n:02}", text) for n, text in enumerate(texts)]
    first, second = FakeAI(calls_left=1), FakeAI()
    with pytest.raises(AIError, match="resets 3pm"):
        run(tmp_path, first, *reviews)
    store = run(tmp_path, second)
    assert (len(first.read), len(second.read)) == (20, 21)
    assert sorted(first.read + second.read) == sorted(texts)
    assert len(store.labelled("place-1")) == 41


def test_one_failed_call_keeps_the_answers_of_calls_made_at_the_same_time(tmp_path: Path) -> None:
    reviews = [review(f"r{n:02}") for n in range(42)]  # calls of 20, 20 and 2 reviews
    ai, all_started = FakeAI(skips=20), Barrier(3, timeout=5)

    def ask(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        all_started.wait()  # a call that has not started when another fails is cancelled
        return ai(instructions, text, schema)

    with pytest.raises(AIError, match="every review"):
        run(tmp_path, ask, *reviews)
    assert len(ReviewStore(tmp_path / "test.sqlite").labelled("place-1")) == 2


def test_an_edited_review_is_labelled_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), review("a", "Nice!"), review("b"))
    ai = FakeAI()
    store = run(tmp_path, ai, review("a", "Laksa too salty"), review("b"))
    assert ai.read == ["Laksa too salty"]
    assert [str(labelled.label) for labelled in store.labelled("place-1")] == ["counted"] * 2


def test_changing_the_model_labels_reviews_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), review("a"))
    ai = FakeAI()
    run(tmp_path, ai, model="stronger")
    assert ai.read == [LONG]


def test_an_answer_that_skips_a_review_is_not_used(tmp_path: Path) -> None:
    with pytest.raises(AIError, match="every review"):
        run(tmp_path, FakeAI(skips=2), review("a"), review("b"))
    assert ReviewStore(tmp_path / "test.sqlite").labelled("place-1") == []


def test_warns_about_reviews_that_can_no_longer_be_labelled(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ReviewStore(tmp_path / "test.sqlite").save_reviews([review("a")])  # its text is gone
    run(tmp_path, FakeAI())
    assert "1 review has no label" in capsys.readouterr().out
