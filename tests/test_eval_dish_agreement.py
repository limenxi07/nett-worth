"""Seam 11 again: a `make eval` run where two AIs find dishes in the trial places' reviews."""

import json
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

from nettworth.ai import AI, Ask
from nettworth.dish_store import DishStore
from nettworth.eval_dish_agreement import AgreementSection
from nettworth.evaluate import evaluate
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Review, ReviewStore
from nettworth.reviews_plus import Label

TEXTS = [f"SECRET {n}" for n in range(3)]


class FakeAI:
    """Names the same dishes in every review."""

    def __init__(self, dishes: Mapping[str, str]) -> None:
        self.dishes = dishes
        self.calls = 0

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        self.calls += 1
        dishes = [{"name": name, "opinion": opinion} for name, opinion in self.dishes.items()]
        return {"reviews": [{"number": r["number"], "dishes": dishes} for r in json.loads(text)]}


def no_files(instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
    raise AssertionError("this section reads no files")


def run(folder: Path, first: Ask, second: Ask) -> str:
    reviews = ReviewStore(folder / "test.sqlite")
    section = AgreementSection(
        {"place-1": "Test Noodles"},
        {
            "small": (first, DishStore(folder / "test.sqlite")),
            "large": (second, DishStore(folder / "second.sqlite")),
        },
        reviews,
        folder / "raw",
    )
    report = folder / "report.md"
    evaluate([section], AI(first, no_files), "small", report, date(2026, 12, 24), True)
    return report.read_text()


def store(folder: Path) -> None:
    reviews = [
        Review(f"r{n}", "place-1", "2026-12-20", 4, text, "", None, ())
        for n, text in enumerate(TEXTS)
    ]
    save_reviews(reviews, folder / "raw", "place-1")
    review_store = ReviewStore(folder / "test.sqlite")
    review_store.save_reviews(reviews)
    review_store.save_labels((r.review_id, Label.COUNTED, "") for r in reviews)


def test_reports_agreement_with_no_pass_mark(tmp_path: Path) -> None:
    store(tmp_path)
    first = FakeAI({"Laksa": "positive", "Satay": "positive", "Kopi": "negative"})
    second = FakeAI({"Curry Laksa": "positive", "Satay": "neutral", "Tea": "positive"})
    report = run(tmp_path, first, second)
    # Each review: laksa agrees. Satay's opinion differs. Kopi and tea have only one reader.
    assert "| 25% agreement on 12 dish mentions | None | No pass mark |" in report
    assert "50% of the 6 mentions both models found" in report
    assert "accuracy" not in report.split("## ")[1].replace("not accuracy", "")


def test_shows_what_each_model_would_list_and_no_review_text(tmp_path: Path) -> None:
    store(tmp_path)
    report = run(tmp_path, FakeAI({"Laksa": "positive"}), FakeAI({"Laksa": "negative"}))
    assert "| Test Noodles | Order: Laksa | Skip: Laksa |" in report
    assert "SECRET" not in report


def test_reads_the_reviews_once_and_still_reports_after_the_text_is_deleted(
    tmp_path: Path,
) -> None:
    store(tmp_path)
    first, second = FakeAI({"Laksa": "positive"}), FakeAI({"Laksa": "positive"})
    run(tmp_path, first, second)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    assert "100% agreement on 3 dish mentions" in run(tmp_path, first, second)
    assert (first.calls, second.calls) == (1, 1)
