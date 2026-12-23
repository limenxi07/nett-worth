"""The date night rule (spec 6.13): is a place's room pleasant enough, judging by its photos?

Each photo of the room has four scores from 1 to 5. A place's score is the average of all of them,
so every photo and every quality counts equally. It gets the tag at 4.0 or more.
"""

from collections.abc import Sequence
from dataclasses import astuple, dataclass
from enum import StrEnum

PHOTOS_NEEDED = 3
PASS_SCORE = 4.0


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


def decide_date_night(photos: Sequence[PhotoScore]) -> DateNightAnswer:
    if len(photos) < PHOTOS_NEEDED:
        return DateNightAnswer(DateNight.NOT_ASSESSED, None, len(photos))
    points = [point for photo in photos for point in astuple(photo)]
    score = sum(points) / len(points)
    answer = DateNight.YES if score >= PASS_SCORE else DateNight.NO
    return DateNightAnswer(answer, score, len(photos))
