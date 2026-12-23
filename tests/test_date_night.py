"""Seam: the date night rule (spec 6.13), from photo scores to an answer."""

import pytest

from nettworth.date_night import DateNight, DateNightAnswer, PhotoScore, decide_date_night

FOUR = PhotoScore(lighting=4, decor=4, comfort=4, tidiness=4)
JUST_UNDER = PhotoScore(lighting=4, decor=4, comfort=4, tidiness=3)
LOVELY = PhotoScore(lighting=5, decor=5, comfort=5, tidiness=5)


def test_an_average_of_exactly_4_gets_the_tag() -> None:
    assert decide_date_night([FOUR] * 3) == DateNightAnswer(DateNight.YES, 4.0, photos=3)


def test_one_point_less_on_one_photo_does_not() -> None:
    found = decide_date_night([FOUR, FOUR, JUST_UNDER])
    assert (found.answer, found.photos) == (DateNight.NO, 3)
    assert found.score == pytest.approx(47 / 12)


def test_a_score_that_only_rounds_to_4_does_not() -> None:
    found = decide_date_night([FOUR] * 14 + [JUST_UNDER])  # 239 / 60 = 3.98
    assert found.answer is DateNight.NO


def test_all_four_qualities_and_all_photos_count_equally() -> None:
    dark = PhotoScore(lighting=1, decor=5, comfort=5, tidiness=5)  # averages 4
    assert decide_date_night([dark, FOUR, FOUR]).answer is DateNight.YES


@pytest.mark.parametrize("photos", [0, 2])
def test_fewer_than_3_photos_is_not_assessed_however_good(photos: int) -> None:
    found = decide_date_night([LOVELY] * photos)
    assert found == DateNightAnswer(DateNight.NOT_ASSESSED, None, photos)
