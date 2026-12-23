"""Seam: the date night rule (spec 6.13), from photo scores to an answer."""

import pytest

from nettworth.date_night import (
    DateNight,
    DateNightAnswer,
    PhotoScore,
    decide_date_night,
    suggests_date_night,
)

FOUR = PhotoScore(lighting=4, decor=4, comfort=4, tidiness=4)
JUST_UNDER = PhotoScore(lighting=4, decor=4, comfort=4, tidiness=3)
LOVELY = PhotoScore(lighting=5, decor=5, comfort=5, tidiness=5)


def test_an_average_of_exactly_4_gets_the_tag() -> None:
    assert decide_date_night([FOUR] * 3, reviews=0) == DateNightAnswer(DateNight.YES, 4.0, 3, 0)


def test_one_point_less_on_one_photo_does_not() -> None:
    found = decide_date_night([FOUR, FOUR, JUST_UNDER], reviews=0)
    assert (found.answer, found.photos) == (DateNight.NO, 3)
    assert found.score == pytest.approx(47 / 12)


def test_a_score_that_only_rounds_to_4_does_not() -> None:
    found = decide_date_night([FOUR] * 14 + [JUST_UNDER], reviews=0)  # 239 / 60 = 3.98
    assert found.answer is DateNight.NO


def test_all_four_qualities_and_all_photos_count_equally() -> None:
    dark = PhotoScore(lighting=1, decor=5, comfort=5, tidiness=5)  # averages 4
    assert decide_date_night([dark, FOUR, FOUR], reviews=0).answer is DateNight.YES


@pytest.mark.parametrize("photos", [0, 2])
def test_fewer_than_3_photos_is_not_assessed_however_good(photos: int) -> None:
    found = decide_date_night([LOVELY] * photos, reviews=0)
    assert found == DateNightAnswer(DateNight.NOT_ASSESSED, None, photos, 0)


def test_2_reviews_are_enough_without_photos() -> None:
    assert decide_date_night([], reviews=2) == DateNightAnswer(DateNight.YES, None, 0, 2)


def test_1_review_is_not() -> None:
    assert decide_date_night([], reviews=1).answer is DateNight.NOT_ASSESSED
    assert decide_date_night([JUST_UNDER] * 3, reviews=1).answer is DateNight.NO


def test_2_reviews_outweigh_photos_that_fall_short() -> None:
    found = decide_date_night([JUST_UNDER] * 3, reviews=2)
    assert found == DateNightAnswer(DateNight.YES, 3.75, 3, 2)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("So ROMANTIC!", True),
        ("Good for a date night", True),
        ("Came for our anniversary", True),
        ("A candlelit room", True),
        ("Quick lunch", False),
        ("My rather unromantic observations", False),
        ("Not a romantic place", False),
        ("Not cheap. Lovely and romantic", True),
        ("Not romantic outside, but romantic inside", True),
    ],
)
def test_which_reviews_suggest_a_date_night(text: str, expected: bool) -> None:
    assert suggests_date_night(text) is expected
