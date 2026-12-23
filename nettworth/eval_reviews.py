"""Evaluation section: does the AI spot freebie and low-detail reviews?

It labels invented reviews whose right label is known, using the same code and prompt as
`make ratings`. The AI's answers change a little between runs, so every review is labelled
RUNS times. The score is the share of all those labels that are right.
"""

from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import batched
from math import ceil
from pathlib import Path
from random import Random

import yaml

from nettworth.ai import CALLS_AT_ONCE, Ask
from nettworth.eval_section import Result
from nettworth.labelling import REVIEWS_PER_CALL, label_batch
from nettworth.reviews_plus import Label, choose_label

PASS_MARK = 0.9
RUNS = 3
MOST_FAILURES_SHOWN = 15

NOTES = f"""\
The score is the average of {RUNS} runs, because the AI's answers change between runs. The \
baseline uses no AI: it looks for words such as "free" together with "review", and for common \
food, price and service words.

These reviews are invented, and were written with help from an AI made by the same company as the \
one being tested. They are tidier than real reviews, so real accuracy may be lower. Some short \
tuning reviews are close to examples in the AI's instructions, which makes them easier. Tricky \
kinds are more common here than in real reviews. Few reviews are kept aside, so one wrong answer \
moves the final score a lot."""

# The baseline's words. Chosen before any results were seen, and not adjusted since.
REWARD_WORDS = {"free", "complimentary", "discount", "voucher", "gift", "off"}
REVIEW_WORDS = {"review", "reviews", "reviewed", "reviewing", "rating", "rate", "rated", "stars"}
DETAIL_WORDS = {
    *("rice", "noodle", "noodles", "laksa", "chicken", "duck", "pork", "beef", "fish", "prawn"),
    *("soup", "coffee", "kopi", "tea", "beer", "cake", "bread", "dessert", "burger", "pasta"),
    *("staff", "waiter", "waitress", "cashier", "auntie", "uncle", "boss", "rude", "friendly"),
    *("price", "expensive", "cheap", "portion", "portions", "queue", "wait", "waited"),
    *("aircon", "seats", "tables", "toilet", "noisy", "dirty", "clean", "view"),
}


@dataclass(frozen=True)
class KnownReview:
    text: str
    label: Label  # the right answer
    kind: str  # for example "Short, names a dish or drink"


@dataclass(frozen=True)
class Marked:
    """One review with the label it was given in each run."""

    review: KnownReview
    given: list[Label]

    @property
    def right(self) -> int:
        return self.given.count(self.review.label)


def load(path: Path) -> list[KnownReview]:
    return [
        KnownReview(text, Label(group["label"]), group["kind"])
        for group in yaml.safe_load(path.read_text())
        for text in group["reviews"]
    ]


class ReviewSection:
    title = "Freebie and low-detail reviews"

    def __init__(self, tuning: Sequence[KnownReview], kept_aside: Sequence[KnownReview]) -> None:
        self.tuning, self.kept_aside = tuning, kept_aside

    def calls(self, final: bool) -> int:
        sets = [self.tuning, self.kept_aside] if final else [self.tuning]
        return RUNS * sum(ceil(len(reviews) / REVIEWS_PER_CALL) for reviews in sets)

    def run(self, ask: Ask, final: bool) -> Result:
        tuning = _mark(self.tuning, ask)
        rows = [_row("Tuning", tuning)]
        judged, where = tuning, _count(self.tuning, "tuning review")
        if final:
            judged = _mark(self.kept_aside, ask)
            where = f"{_count(self.kept_aside, 'review')} kept aside"
            rows.append(_row("Kept aside", judged))
        accuracy = _accuracy(judged)
        return Result(
            score=f"{_percent(accuracy)} on {where}",
            pass_mark=f"{_percent(PASS_MARK)} accuracy",
            passed=accuracy >= PASS_MARK,
            # Failures come from the tuning reviews only. Showing the others would invite
            # someone to improve the prompt to suit them.
            details="\n".join(
                [NOTES, "", *_scores(rows), "", *_kinds(tuning), "", *_wrong(tuning)]
            ),
        )


def _mark(reviews: Sequence[KnownReview], ask: Ask) -> list[Marked]:
    """Label every review RUNS times, in a different order each time.

    The order matters because the AI reads 20 reviews at once, and similar neighbours could
    make them easier. The seed is the run's number, so the orders are the same every time.
    """
    orders = [Random(run).sample(range(len(reviews)), len(reviews)) for run in range(RUNS)]
    batches = [batch for order in orders for batch in batched(order, REVIEWS_PER_CALL)]
    texts = [[reviews[i].text for i in batch] for batch in batches]
    with ThreadPoolExecutor(max_workers=CALLS_AT_ONCE) as pool:
        answers = pool.map(lambda batch: label_batch(batch, ask), texts)
        # Batches come back in run order, so each review's labels are in run order too.
        given: list[list[Label]] = [[] for _ in reviews]
        for batch, labels in zip(batches, answers, strict=True):
            for i, label in zip(batch, labels, strict=True):
                given[i].append(label)
    return [Marked(review, labels) for review, labels in zip(reviews, given, strict=True)]


def baseline(text: str) -> Label:
    """Label a review by keywords alone, to show what the AI adds."""
    words = {word.strip(".,!?:()\"'").lower() for word in text.split()}
    freebie = bool(words & REWARD_WORDS and words & REVIEW_WORDS)
    return choose_label(text, freebie, has_detail="$" in text or bool(words & DETAIL_WORDS))


def _accuracy(marked: Sequence[Marked]) -> float:
    return sum(m.right for m in marked) / (RUNS * len(marked))


def _baseline_accuracy(marked: Sequence[Marked]) -> float:
    return sum(baseline(m.review.text) is m.review.label for m in marked) / len(marked)


def _scores(rows: list[str]) -> list[str]:
    return [
        "| Reviews | How many | AI, average | AI, lowest to highest run | Baseline |",
        "|---|---|---|---|---|",
        *rows,
    ]


def _row(name: str, marked: Sequence[Marked]) -> str:
    runs = [
        sum(m.given[run] is m.review.label for m in marked) / len(marked) for run in range(RUNS)
    ]
    return (
        f"| {name} | {len(marked)} | {_percent(_accuracy(marked))} "
        f"| {_percent(min(runs))} to {_percent(max(runs))} "
        f"| {_percent(_baseline_accuracy(marked))} |"
    )


def _kinds(marked: Sequence[Marked]) -> list[str]:
    lines = [
        "### By kind of tuning review",
        "",
        "| Kind | Right label | How many | AI | Baseline |",
        "|---|---|---|---|---|",
    ]
    for kind in dict.fromkeys(m.review.kind for m in marked):
        same = [m for m in marked if m.review.kind == kind]
        lines.append(
            f"| {kind} | {same[0].review.label} | {len(same)} "
            f"| {_percent(_accuracy(same))} | {_percent(_baseline_accuracy(same))} |"
        )
    return lines


def _wrong(marked: Sequence[Marked]) -> list[str]:
    wrong = sorted((m for m in marked if m.right < RUNS), key=lambda m: m.right)
    if not wrong:
        return ["### Tuning reviews the AI got wrong", "", "None."]
    lines = [
        "### Tuning reviews the AI got wrong",
        "",
        f"{len(wrong)} of {len(marked)} went wrong at least once. "
        f"This lists up to {MOST_FAILURES_SHOWN}, worst first.",
        "",
        "| Review | Right label | AI said | Wrong in |",
        "|---|---|---|---|",
    ]
    for m in wrong[:MOST_FAILURES_SHOWN]:
        said = Counter(label for label in m.given if label is not m.review.label)
        lines.append(
            f"| {m.review.text} | {m.review.label} | {', '.join(said)} "
            f"| {RUNS - m.right} of {RUNS} |"
        )
    return lines


def _count(reviews: Sequence[KnownReview], name: str) -> str:
    return f"{len(reviews)} {name}{'' if len(reviews) == 1 else 's'}"


def _percent(share: float) -> str:
    return f"{share * 100:.1f}".removesuffix(".0") + "%"
