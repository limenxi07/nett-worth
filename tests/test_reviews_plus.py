"""Seam 8: the Reviews+ rules. Which reviews count, and the rating they give."""

from datetime import date, timedelta

import pytest

from nettworth.reviews_plus import (
    Label,
    LabelledReview,
    ReviewsPlus,
    calculate,
    choose_label,
)

TODAY = date(2026, 12, 23)


def reviews(count: int, stars: int = 4, label: Label = Label.COUNTED) -> list[LabelledReview]:
    """`count` reviews, one a day, newest first, starting today."""
    return [
        LabelledReview((TODAY - timedelta(days=n)).isoformat(), stars, label) for n in range(count)
    ]


@pytest.mark.parametrize(
    ("english", "freebie", "has_detail", "expected"),
    [
        ("", False, False, Label.BLANK),
        ("  \n", False, False, Label.BLANK),
        ("Nice!", False, False, Label.LOW_DETAIL),
        ("Laksa too salty", False, True, Label.COUNTED),
        ("I really like it", False, False, Label.LOW_DETAIL),  # 4 words
        ("I really like it here", False, False, Label.COUNTED),  # 5 words
        ("Really like it 😋 !!", False, False, Label.LOW_DETAIL),  # emoji are not words
        ("Free drink for reviewing", True, True, Label.FREEBIE),
        ("They gave us a free drink for a five star review", True, True, Label.FREEBIE),
    ],
)
def test_which_reviews_count(
    english: str, freebie: bool, has_detail: bool, expected: Label
) -> None:
    assert choose_label(english, freebie, has_detail) is expected


@pytest.mark.parametrize("stars", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("label", [Label.BLANK, Label.LOW_DETAIL, Label.FREEBIE])
def test_excluded_reviews_never_change_the_rating(stars: int, label: Label) -> None:
    result = calculate(reviews(20, stars=3) + reviews(30, stars, label), TODAY)
    assert (result.rating, result.counted) == (3.0, 20)


def test_uses_only_the_newest_50_counted_reviews() -> None:
    old = [LabelledReview("2025-01-01", 1, Label.COUNTED)] * 10
    result = calculate(old + reviews(50, stars=5), TODAY)  # given out of order
    assert result == ReviewsPlus(5.0, 50, "2026-11-04", "2026-12-23", False, {})


def test_20_counted_reviews_are_enough_and_19_are_not() -> None:
    assert calculate(reviews(20), TODAY).rating == 4.0
    result = calculate(reviews(19), TODAY)
    assert (result.rating, result.counted) == (None, 19)


def test_no_reviews_at_all() -> None:
    assert calculate([], TODAY) == ReviewsPlus(None, 0, None, None, False, {})


def test_rating_has_one_decimal_place_with_halves_rounded_up() -> None:
    assert calculate(reviews(15, 4) + reviews(5, 5), TODAY).rating == 4.3  # mean is 4.25
    assert calculate(reviews(19, 4) + reviews(5, 5), TODAY).rating == 4.2  # mean is 4.208


@pytest.mark.parametrize(
    ("day", "shown"), [("2025-12-23", True), ("2025-12-22", False), ("2026-12-23", True)]
)
def test_one_freebie_in_the_last_12_months_sets_the_label_and_costs_no_points(
    day: str, shown: bool
) -> None:
    result = calculate([*reviews(20), LabelledReview(day, 5, Label.FREEBIE)], TODAY)
    assert (result.freebies_for_reviews, result.rating) == (shown, 4.0)


def test_tallies_what_was_left_out() -> None:
    left_out = reviews(3, label=Label.BLANK) + reviews(2, label=Label.LOW_DETAIL)
    assert calculate(reviews(20) + left_out, TODAY).excluded == {
        Label.BLANK: 3,
        Label.LOW_DETAIL: 2,
    }
