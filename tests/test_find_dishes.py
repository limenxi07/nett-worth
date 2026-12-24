"""Seam 18: a whole `make dishes` run, with the AI replaced by simple rules."""

import json
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from nettworth.ai import AIError, Ask
from nettworth.dish_store import DishStore
from nettworth.dishes import Opinion, count_mentions
from nettworth.find_dishes import find_dishes
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Review, ReviewStore
from nettworth.reviews_plus import Label

PLACES = {"place-1": "Test Noodles", "place-2": "Quiet Cafe"}


def review(review_id: str, text: str, **changes: object) -> Review:
    base = Review(review_id, "place-1", "2026-12-20", 4, text, "", None, ())
    return replace(base, **changes)  # type: ignore[arg-type]


class FakeAI:
    """Finds "laksa" and "satay". Likes them unless the review says "bad"."""

    def __init__(self, skips: int | None = None) -> None:
        self.skips = skips
        self.read: list[list[str]] = []
        self.known: list[list[str]] = []  # the dish names it was given to use again

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        asked = json.loads(text)
        if isinstance(asked, dict):
            self.known.append(asked["dish_names"])
            asked = asked["reviews"]
        self.read.append([item["text"] for item in asked])
        return {
            "reviews": [
                {
                    "number": item["number"],
                    "dishes": [
                        {
                            "name": dish,
                            "opinion": "negative" if "bad" in item["text"] else "positive",
                        }
                        for dish in ("Laksa", "Satay")
                        if dish.lower() in item["text"].lower()
                    ],
                }
                for item in asked
                if item["number"] != self.skips
            ]
        }


class FakeMerger:
    """Finds these repeats, whatever names it is given."""

    def __init__(self, *groups: tuple[str, list[str]]) -> None:
        self.groups = groups
        self.read: list[list[str]] = []

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        self.read.append(json.loads(text))
        return {"groups": [{"name": name, "same": same} for name, same in self.groups]}


def run(
    folder: Path,
    ai: Ask,
    *reviews: Review,
    labels: Mapping[str, Label] | None = None,
    model: str = "small",
    merger: Ask | None = None,
) -> DishStore:
    """Store and label these reviews as earlier commands would, then find every place's dishes.

    Reviews count unless `labels` says otherwise.
    """
    database = folder / "test.sqlite"
    review_store, dish_store = ReviewStore(database), DishStore(database)
    if reviews:
        save_reviews(list(reviews), folder / "raw", "place-1")
        review_store.save_reviews(reviews)
        review_store.save_labels(
            (r.review_id, (labels or {}).get(r.review_id, Label.COUNTED), "") for r in reviews
        )
    names_ai = merger or FakeMerger()
    find_dishes(PLACES, ai, model, names_ai, "large", review_store, dish_store, folder / "raw")
    return dish_store


LIKED = [review(f"r{n}", f"Great laksa {n}") for n in range(3)]
DISLIKED = [review(f"s{n}", f"The satay is bad {n}") for n in range(3)]


def test_prints_each_places_dishes_or_that_there_are_not_enough(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *LIKED, *DISLIKED)
    printed = capsys.readouterr().out
    assert "Test Noodles | Order this: Laksa | Maybe skip: Satay" in printed
    assert "Quiet Cafe | Not enough dish mentions" in printed
    assert "1 of 2 places have a dish to order or skip" in printed


def test_reads_only_counted_reviews_in_english_with_one_call_a_place(tmp_path: Path) -> None:
    ai = FakeAI()
    run(
        tmp_path,
        ai,
        review("a", "好吃的叻沙", translation="Tasty laksa"),
        review("b", "Laksa"),
        review("c", "Free laksa for a review"),
        review("d", "Satay was fine"),
        labels={"b": Label.LOW_DETAIL, "c": Label.FREEBIE},
    )
    assert ai.read == [["Tasty laksa", "Satay was fine"]]


def test_reads_only_the_newest_50_as_reviews_plus_does(tmp_path: Path) -> None:
    ai = FakeAI()
    old = review("old", "Old laksa", date="2020-01-01")
    run(tmp_path, ai, old, *(review(f"r{n:02}", f"Laksa {n}") for n in range(50)))
    assert len(ai.read[0]) == 50 and "Old laksa" not in ai.read[0]


def test_stores_how_often_each_dish_was_mentioned_and_no_review_text(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI(), *LIKED, review("x", "SECRET-TEXT bad laksa"))
    assert count_mentions(store.opinions("place-1").values()) == {
        "Laksa": {Opinion.POSITIVE: 3, Opinion.NEUTRAL: 0, Opinion.NEGATIVE: 1}
    }
    assert b"SECRET-TEXT" not in (tmp_path / "test.sqlite").read_bytes()


def test_does_not_print_how_often_a_dish_was_mentioned(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *LIKED)
    (line,) = [line for line in capsys.readouterr().out.splitlines() if "Test Noodles" in line]
    assert "3" not in line


def test_a_second_run_asks_nothing_unless_a_review_or_the_model_changed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *LIKED)
    same, edited, other_model = FakeAI(), FakeAI(), FakeAI()
    run(tmp_path, same)
    assert same.read == []
    assert "Order this: Laksa" in capsys.readouterr().out
    store = run(tmp_path, edited, *LIKED[:2], review("r2", "Laksa went bad"))
    assert edited.read == [["Laksa went bad"]]
    assert count_mentions(store.opinions("place-1").values())["Laksa"][Opinion.NEGATIVE] == 1
    run(tmp_path, other_model, model="large")
    assert len(other_model.read) == 1


def test_says_how_many_calls_it_will_make_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *LIKED)
    assert capsys.readouterr().out.startswith("1 AI call")


def test_an_answer_that_leaves_out_a_review_is_not_saved(tmp_path: Path) -> None:
    with pytest.raises(AIError, match="every review"):
        run(tmp_path, FakeAI(skips=2), *LIKED)
    assert DishStore(tmp_path / "test.sqlite").read("place-1") == {}


def test_dishes_are_kept_after_the_review_text_is_deleted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *LIKED)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    capsys.readouterr()
    ai = FakeAI()
    run(tmp_path, ai)
    assert ai.read == []
    assert "Order this: Laksa" in capsys.readouterr().out


def test_a_place_never_read_is_unknown_once_its_text_is_deleted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    save_and_delete = ReviewStore(tmp_path / "test.sqlite")
    save_and_delete.save_reviews(LIKED)
    save_and_delete.save_labels((r.review_id, Label.COUNTED, "") for r in LIKED)
    run(tmp_path, FakeAI())
    assert "Test Noodles | Unknown: its review text is deleted" in capsys.readouterr().out


def test_a_new_review_is_read_alone_and_added_to_what_was_read_before(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), *LIKED, merger=FakeMerger())
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    ai = FakeAI()
    store = run(tmp_path, ai, review("new", "The laksa is bad", date="2027-01-20"))
    assert ai.read == [["The laksa is bad"]]
    assert ai.known == [["Laksa"]]  # so that it words the same dish the same way
    assert store.read("place-1").keys() == {"r0", "r1", "r2", "new"}
    assert count_mentions(store.opinions("place-1").values())["Laksa"] == {
        Opinion.POSITIVE: 3, Opinion.NEUTRAL: 0, Opinion.NEGATIVE: 1,
    }  # fmt: skip


def test_a_place_read_for_the_first_time_is_given_no_names(tmp_path: Path) -> None:
    ai = FakeAI()
    run(tmp_path, ai, *LIKED)
    assert ai.known == []


def test_a_name_already_joined_to_another_is_given_as_the_one_in_use(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), *MIX, merger=FakeMerger(("Laksa", ["Laksa", "Satay"])))
    ai = FakeAI()
    run(tmp_path, ai, *MIX, review("d", "Laksa again"))
    assert ai.known == [["Laksa"]]


def test_a_review_that_no_longer_counts_is_left_out_even_if_text_is_deleted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI(), *LIKED)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    ReviewStore(tmp_path / "test.sqlite").save_labels([("r0", Label.FREEBIE, "")])
    capsys.readouterr()
    run(tmp_path, FakeAI())
    assert "Test Noodles | Not enough dish mentions" in capsys.readouterr().out


def test_a_place_with_no_labels_yet_is_unknown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ReviewStore(tmp_path / "test.sqlite").save_reviews(LIKED)
    run(tmp_path, FakeAI())
    assert "Test Noodles | Unknown: run `make ratings` first" in capsys.readouterr().out


MIX = [review("a", "Great laksa"), review("b", "Laksa!"), review("c", "Great satay")]


def test_a_dish_with_two_names_is_listed_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    merger = FakeMerger(("Laksa", ["Laksa", "Satay"]))
    store = run(tmp_path, FakeAI(), *MIX, merger=merger)
    printed = capsys.readouterr().out
    assert "Test Noodles | Order this: Laksa\n" in printed  # 2 reviewers and 1 make 3
    assert "Test Noodles: Satay is Laksa" in printed  # so a wrong merge can be seen
    assert merger.read == [["Laksa", "Satay"]]  # dish names only, never review text
    assert "Satay" in store.opinions("place-1")["c"]  # the name first read is kept


def test_names_are_checked_again_only_if_they_change(tmp_path: Path) -> None:
    first, same, changed = FakeMerger(), FakeMerger(), FakeMerger()
    run(tmp_path, FakeAI(), *MIX, merger=first)
    run(tmp_path, FakeAI(), merger=same)
    run(tmp_path, FakeAI(), *MIX[:2], review("c", "No dish"), merger=changed)
    assert (len(first.read), len(same.read)) == (1, 0)
    assert changed.read == []  # one name left, so nothing can repeat


def test_a_merge_goes_once_its_names_are_gone(tmp_path: Path) -> None:
    store = run(tmp_path, FakeAI(), *MIX, merger=FakeMerger(("Satay", ["Laksa", "Satay"])))
    assert store.names("place-1") == {"Laksa": "Satay"}
    store = run(tmp_path, FakeAI(), *MIX[:2], review("c", "No dish"))
    assert store.names("place-1") == {}


def test_names_can_still_be_merged_after_the_review_text_is_deleted(tmp_path: Path) -> None:
    run(tmp_path, FakeAI(), *MIX)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    merger = FakeMerger(("Laksa", ["Laksa", "Satay"]))
    store = DishStore(tmp_path / "test.sqlite")
    store.save_names("place-1", "older instructions", {})
    assert run(tmp_path, FakeAI(), merger=merger).names("place-1") == {"Satay": "Laksa"}


def test_a_merge_of_names_that_were_not_listed_is_ignored(tmp_path: Path) -> None:
    merger = FakeMerger(("Curry", ["Laksa", "Curry"]), ("Soup", ["Laksa", "Satay"]))
    # "Curry" was never listed, so that leaves one name. "Soup" is not one of the names it joins.
    assert run(tmp_path, FakeAI(), *MIX, merger=merger).names("place-1") == {}
