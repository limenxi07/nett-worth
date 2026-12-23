"""The date night rule (spec 6.13). A place gets the tag in either of two ways:

- **Photos:** each photo of the room has four scores from 1 to 5. The place's score is the average
  of all of them, so every photo and every quality counts equally. 4.0 or more gets the tag.
- **Reviews:** at least 2 of its newest 60 reviews call it romantic, or mention a date night, an
  anniversary or candlelight. One is not enough, because it may be a family's anniversary lunch.

Either is enough, because most places have too few photos of the room to judge.
"""

import re
from collections.abc import Sequence
from dataclasses import astuple, dataclass
from enum import StrEnum

PHOTOS_NEEDED = 3
PASS_SCORE = 4.0
REVIEWS_NEEDED = 2
NEWEST_REVIEWS = 60  # so that a place is not tagged for what it was like years ago

WORDS = re.compile(r"\b(romantic|date night|anniversary|candlelit)\b")
NOT_WORDS = {"not", "no", "never", "hardly", "isn't", "wasn't", "isn’t", "wasn’t"}


class DateNight(StrEnum):
    YES = "Date night"
    NO = "No tag"
    NOT_ASSESSED = "Not assessed"


@dataclass(frozen=True)
class PhotoScore:
    """One photo that shows the place itself. Each quality is from 1 to 5."""

    lighting: int
    decor: int
    comfort: int  # and spacing of seating
    tidiness: int


@dataclass(frozen=True)
class DateNightAnswer:
    answer: DateNight
    score: float | None  # not rounded, so 3.98 cannot pass as 4.0. None if not assessed.
    photos: int  # how many could be used
    reviews: int  # how many suggest a date night


def decide_date_night(photos: Sequence[PhotoScore], reviews: int) -> DateNightAnswer:
    """`photos` are the usable ones, and `reviews` is how many reviews suggest a date night."""
    score = None
    if len(photos) >= PHOTOS_NEEDED:
        points = [point for photo in photos for point in astuple(photo)]
        score = sum(points) / len(points)

    if reviews >= REVIEWS_NEEDED or (score is not None and score >= PASS_SCORE):
        answer = DateNight.YES
    elif score is None:
        answer = DateNight.NOT_ASSESSED
    else:
        answer = DateNight.NO
    return DateNightAnswer(answer, score, len(photos), reviews)


def suggests_date_night(review: str) -> bool:
    """Whether a review uses one of the words, without "not" or similar up to 3 words before it."""
    text = review.lower()
    return any(
        not NOT_WORDS & set(re.split(r"[.!?]", text[: found.start()])[-1].split()[-3:])
        for found in WORDS.finditer(text)
    )
