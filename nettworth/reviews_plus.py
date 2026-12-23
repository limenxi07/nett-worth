"""The Reviews+ rules: which reviews count, and the rating they give (spec 6.10).

The AI only answers two questions about each review: was something given for it, and does it
mention a specific detail? Everything else is decided here, by rules that can be explained.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

NEWEST_USED = 50
FEWEST_FOR_A_RATING = 20
FEWEST_WORDS = 5  # a review with fewer words than this needs a specific detail to count


class Label(StrEnum):
    COUNTED = "counted"
    BLANK = "blank"
    LOW_DETAIL = "low-detail"
    FREEBIE = "freebie"


@dataclass(frozen=True)
class LabelledReview:
    date: str
    stars: int
    label: Label


@dataclass(frozen=True)
class ReviewsPlus:
    rating: float | None  # None means "Not enough data"
    counted: int
    oldest: str | None  # dates of the oldest and newest reviews used
    newest: str | None
    freebies_for_reviews: bool
    excluded: Mapping[Label, int]  # internal: never shown or published


def choose_label(english: str, freebie: bool, has_detail: bool) -> Label:
    """Label one review. Stars are not an input, so every star level gets the same rule.

    Dropping only 5-star "Nice!" reviews, for example, would push every rating down.
    """
    if not english.strip():
        return Label.BLANK
    if freebie:  # checked before length, so a short freebie review still sets the warning
        return Label.FREEBIE
    if _words(english) < FEWEST_WORDS and not has_detail:
        return Label.LOW_DETAIL
    return Label.COUNTED


def calculate(reviews: Iterable[LabelledReview], today: date) -> ReviewsPlus:
    """Reviews+ for one place: the mean stars of its newest 50 counted reviews."""
    newest_first = sorted(reviews, key=lambda review: review.date, reverse=True)
    used = [review for review in newest_first if review.label is Label.COUNTED][:NEWEST_USED]
    # A freebie review is already left out of the mean. It also sets a warning, but takes no
    # points off: any penalty would be arbitrary, and one false review could hurt a stall.
    a_year_ago = _a_year_before(today).isoformat()
    return ReviewsPlus(
        rating=_mean([review.stars for review in used])
        if len(used) >= FEWEST_FOR_A_RATING
        else None,
        counted=len(used),
        oldest=used[-1].date if used else None,
        newest=used[0].date if used else None,
        freebies_for_reviews=any(
            review.label is Label.FREEBIE and review.date >= a_year_ago for review in newest_first
        ),
        excluded=Counter(
            review.label for review in newest_first if review.label is not Label.COUNTED
        ),
    )


def _words(text: str) -> int:
    """Words containing a letter or digit, so emoji and stray punctuation do not count."""
    return sum(any(character.isalnum() for character in word) for word in text.split())


def _mean(stars: list[int]) -> float:
    """The mean to one decimal place, with halves rounded up: 4.25 gives 4.3.

    Python's round() would turn 4.25 into 4.2.
    """
    exact = Decimal(sum(stars)) / len(stars)
    return float(exact.quantize(Decimal("0.1"), ROUND_HALF_UP))


def _a_year_before(day: date) -> date:
    if (day.month, day.day) == (2, 29):
        day = day.replace(day=28)
    return day.replace(year=day.year - 1)
