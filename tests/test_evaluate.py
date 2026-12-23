"""Seam 11: a whole `make eval` run, with the AI replaced by simple rules."""

import json
from collections import Counter
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from threading import Lock
from typing import Any

import pytest

from nettworth.ai import AI, AIError, Ask
from nettworth.eval_reviews import KnownReview, ReviewSection, load
from nettworth.eval_section import Result, Section
from nettworth.evaluate import ROOT, evaluate
from nettworth.labelling import INSTRUCTIONS
from nettworth.reviews_plus import Label

TODAY = date(2026, 12, 23)
SHORT = KnownReview("Shiok!", Label.LOW_DETAIL, "Praise")
DISH = KnownReview("Laksa too salty", Label.COUNTED, "Dish")
GIFT = KnownReview("They gave me a gift for this review", Label.FREEBIE, "Reward")
KEPT_ASIDE = KnownReview("Kept aside laksa", Label.COUNTED, "Dish")


class FakeAI:
    """Calls "gift" a freebie and "laksa" a detail, except for reviews it gets `wrong`.

    `wrong` maps a review to how many times it is misread before it is read correctly.
    """

    def __init__(self, wrong: Mapping[str, int] | None = None) -> None:
        self.wrong = Counter(wrong or {})
        self.calls = 0
        self.lock = Lock()  # calls arrive several at a time

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        with self.lock:
            self.calls += 1
            return {"reviews": [self._answer(item) for item in json.loads(text)]}

    def _answer(self, item: Mapping[str, Any]) -> dict[str, Any]:
        text = item["text"].lower()
        misread = self.wrong[item["text"]] > 0
        self.wrong[item["text"]] -= misread
        return {
            "number": item["number"],
            "freebie": "gift" in text,
            "specific_detail": ("laksa" in text) != misread,
        }


class OtherSection:
    """A section that has nothing to do with reviews, as later tickets will add."""

    title = "Menus"

    def calls(self, final: bool) -> int:
        return 7

    def run(self, ai: AI, final: bool) -> Result:
        return Result("80% on menus", "95% exact prices", False, "Menu details")


def no_files(instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
    raise AssertionError("the review section only reads text")


def run(folder: Path, ask: Ask, *sections: Section, final: bool = False) -> str:
    report = folder / "eval" / "report.md"
    evaluate(sections, AI(ask, no_files), "small", report, TODAY, final)
    return report.read_text()


def reviews(*tuning: KnownReview) -> ReviewSection:
    return ReviewSection(tuning, [KEPT_ASIDE])


def test_reports_the_score_against_the_pass_mark(tmp_path: Path) -> None:
    report = run(tmp_path, FakeAI(), reviews(SHORT, DISH, GIFT))
    assert "| 100% on 3 tuning reviews | 90% accuracy | Pass |" in report


def test_a_score_under_the_pass_mark_fails(tmp_path: Path) -> None:
    report = run(tmp_path, FakeAI({"Laksa too salty": 9}), reviews(SHORT, DISH, GIFT))
    assert "| 66.7% on 3 tuning reviews | 90% accuracy | Fail |" in report


def test_exactly_the_pass_mark_passes_and_just_under_does_not_round_up(tmp_path: Path) -> None:
    ten = [KnownReview(f"Laksa {n}", Label.COUNTED, "Dish") for n in range(10)]
    assert "90% on 10 tuning reviews | 90% accuracy | Pass" in run(
        tmp_path, FakeAI({"Laksa 0": 3}), reviews(*ten)
    )
    # 4 wrong answers out of 39 (13 reviews, 3 runs each) is 89.7%.
    thirteen = [KnownReview(f"Laksa {n}", Label.COUNTED, "Dish") for n in range(13)]
    assert "89.7% on 13 tuning reviews | 90% accuracy | Fail" in run(
        tmp_path, FakeAI({"Laksa 0": 3, "Laksa 1": 1}), reviews(*thirteen)
    )


def test_shows_how_much_the_score_varies_between_runs(tmp_path: Path) -> None:
    report = run(tmp_path, FakeAI({"Laksa too salty": 1}), reviews(SHORT, DISH))
    assert "| Tuning | 2 | 83.3% | 50% to 100% |" in report


def test_compares_with_a_keyword_baseline(tmp_path: Path) -> None:
    trap = KnownReview("Free wifi, and I saw the good reviews", Label.COUNTED, "Trap")
    report = run(tmp_path, FakeAI(), reviews(GIFT, SHORT, trap, DISH))
    # Keywords get the trap wrong, because it says both "free" and "reviews".
    assert "| Tuning | 4 | 100% | 100% to 100% | 75% |" in report


def test_lists_tuning_reviews_that_went_wrong(tmp_path: Path) -> None:
    report = run(tmp_path, FakeAI({"Laksa too salty": 2}), reviews(SHORT, DISH))
    assert "| Laksa too salty | counted | low-detail | 2 of 3 |" in report
    assert "| Shiok! |" not in report


def test_reviews_kept_aside_are_not_sent_to_the_ai_until_the_final_run(tmp_path: Path) -> None:
    ai = FakeAI({KEPT_ASIDE.text: 9})
    report = run(tmp_path, ai, reviews(SHORT, DISH))
    assert ai.wrong[KEPT_ASIDE.text] == 9  # never read
    assert "not the final score" in report


def test_the_final_run_is_judged_on_the_reviews_kept_aside(tmp_path: Path) -> None:
    ai = FakeAI({KEPT_ASIDE.text: 9})
    report = run(tmp_path, ai, reviews(SHORT, DISH), final=True)
    assert "| 0% on 1 review kept aside | 90% accuracy | Fail |" in report
    assert "| Tuning | 2 | 100% |" in report
    assert "not the final score" not in report
    assert KEPT_ASIDE.text not in report  # seeing it would tempt someone to tune for it


@pytest.mark.parametrize("final", [False, True])
def test_says_how_many_calls_it_will_make_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], final: bool
) -> None:
    many = [KnownReview(f"Laksa {n}", Label.COUNTED, "Dish") for n in range(21)]
    ai = FakeAI()
    run(tmp_path, ai, reviews(*many), OtherSection(), final=final)
    expected = 9 if final else 6  # 3 runs of 2 batches, and 1 more batch kept aside
    assert ai.calls == expected
    printed = capsys.readouterr().out
    assert printed.startswith(f"{expected + 7} AI calls")
    assert "Pro plan" in printed


def test_another_section_can_be_added_beside_the_reviews(tmp_path: Path) -> None:
    report = run(tmp_path, FakeAI(), reviews(DISH), OtherSection())
    assert "| Menus | 80% on menus | 95% exact prices | Fail |" in report
    assert "## Menus" in report and "Menu details" in report
    assert "| 100% on 1 tuning review | 90% accuracy | Pass |" in report


def test_stopping_at_the_limit_keeps_the_last_report(tmp_path: Path) -> None:
    before = run(tmp_path, FakeAI(), reviews(DISH))

    def limited(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        raise AIError("You've hit your session limit · resets 3pm")

    with pytest.raises(AIError, match="resets 3pm"):
        run(tmp_path, limited, reviews(SHORT))
    assert (tmp_path / "eval" / "report.md").read_text() == before


def test_the_committed_reviews_are_100_with_20_kept_aside() -> None:
    tuning = load(ROOT / "eval" / "reviews" / "tuning.yaml")
    final = load(ROOT / "eval" / "reviews" / "kept_aside.yaml")
    assert (len(tuning), len(final)) == (80, 20)
    assert len({review.text for review in tuning + final}) == 100
    assert {review.kind for review in tuning} == {review.kind for review in final}
    given_away = [r.text for r in tuning + final if f'"{r.text}"' in INSTRUCTIONS]
    assert given_away == []
