"""The peak-time rules (spec 6.9). All figures are invented: no listing so far has popular times."""

from collections.abc import Iterable, Mapping

import pytest

from nettworth.peak_times import MEALTIMES, busiest_days, mealtime, queue_mealtimes
from nettworth.review_topics import Queue, Topics

BREAKFAST, LUNCH, TEA, DINNER, SUPPER = MEALTIMES


@pytest.mark.parametrize(
    ("hours", "expected"),
    [
        (range(5, 11), BREAKFAST),
        (range(11, 15), LUNCH),
        (range(15, 18), TEA),  # 5 pm to 6 pm is also Dinner, but it starts in Tea
        (range(18, 22), DINNER),  # 9 pm to 10 pm is also Supper, but it starts in Dinner
        ((22, 23, 0, 1, 2, 3, 4), SUPPER),  # past midnight
    ],
)
def test_an_hour_takes_the_mealtime_it_starts_in(hours: Iterable[int], expected: Queue) -> None:
    assert {mealtime(hour) for hour in hours} == {expected}


def week(**days: Mapping[int, int]) -> dict[str, dict[str, int]]:
    """As the scraper gives them: hours are text, and most are quiet."""
    return {
        day.capitalize(): {str(hour): busy for hour, busy in ({12: 10} | dict(hours)).items()}
        for day, hours in days.items()
    }


def test_shows_the_two_busiest_days_with_the_busiest_first() -> None:
    times = week(monday={12: 85}, thursday={12: 90}, friday={12: 100, 13: 95}, sunday={12: 20})
    assert busiest_days(times) == ["Fri, lunch (12–2 pm)", "Thu, lunch (12–1 pm)"]


def test_a_peak_is_80_percent_or_more_of_the_busiest_hour_in_the_week() -> None:
    assert busiest_days(week(friday={12: 50, 13: 40, 14: 39})) == ["Fri, lunch (12–2 pm)"]
    # Saturday is the second busiest day, but none of its hours is a peak.
    assert busiest_days(week(friday={12: 100}, saturday={12: 79})) == ["Fri, lunch (12–1 pm)"]
    assert busiest_days(week(friday={12: 100}, saturday={12: 80}))[1] == "Sat, lunch (12–1 pm)"


def test_days_with_equally_busy_hours_are_ordered_by_the_whole_day_then_the_week() -> None:
    times = week(monday={12: 100}, tuesday={12: 100}, sunday={12: 100, 19: 30})
    assert [day[:3] for day in busiest_days(times)] == ["Sun", "Mon"]


@pytest.mark.parametrize(
    ("busy", "expected"),
    [
        ((11, 12), "lunch (11 am–1 pm)"),
        ((9, 10), "breakfast (9–11 am)"),
        ((12, 14), "lunch (12–1 pm, 2–3 pm)"),
        ((12, 19), "lunch (12–1 pm) and dinner (7–8 pm)"),
        ((8, 12, 19), "breakfast (8–9 am), lunch (12–1 pm) and dinner (7–8 pm)"),
        ((17, 18), "tea (5–6 pm) and dinner (6–7 pm)"),
        ((23,), "supper (11 pm–12 am)"),
        ((0, 1), "supper (12–2 am)"),
        ((22, 23, 0), "supper (10 pm–1 am)"),  # past midnight, so 0 comes after 23
        ((4, 5), "breakfast (5–6 am) and supper (4–5 am)"),
    ],
)
def test_describes_a_days_peak_hours_by_mealtime(busy: tuple[int, ...], expected: str) -> None:
    hours = {12: 0} | dict.fromkeys(busy, 100)
    assert busiest_days(week(saturday=hours)) == [f"Sat, {expected}"]


def test_no_popular_times_give_no_days() -> None:
    assert busiest_days({}) == []
    assert busiest_days({"Monday": {}}) == []
    assert busiest_days({"Monday": {"12": 0}}) == []


def said(*queues: Queue) -> Topics:
    return Topics(queues=queues)


def test_3_reviews_must_mention_queues_at_the_same_mealtime() -> None:
    assert queue_mealtimes([said(LUNCH), said(LUNCH), said(DINNER)]) == []
    assert queue_mealtimes([said(LUNCH), said(LUNCH), said(LUNCH, DINNER)]) == [LUNCH]


def test_mealtimes_are_in_the_order_of_the_day() -> None:
    assert queue_mealtimes([said(SUPPER, LUNCH)] * 3) == [LUNCH, SUPPER]


def test_queues_with_no_time_are_not_a_mealtime() -> None:
    assert queue_mealtimes([said(Queue.NO_TIME)] * 5) == []
