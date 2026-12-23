"""Seam: the date night rule (spec 6.13), from reviews to an answer."""

import pytest

from nettworth.date_night import DateNight, decide_date_night, suggests_date_night


@pytest.mark.parametrize(
    ("reviews", "expected"), [(0, DateNight.NO), (1, DateNight.NO), (2, DateNight.YES)]
)
def test_2_reviews_give_the_tag(reviews: int, expected: DateNight) -> None:
    assert decide_date_night(reviews) is expected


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
