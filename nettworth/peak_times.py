"""When a place is crowded (spec 6.9): its peak hours from Google's popular times, or the mealtimes
at which reviews mention queues. Neither says how busy it is right now.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from itertools import groupby

from nettworth.hours import DAYS
from nettworth.review_topics import Queue, Topics

# When each mealtime starts, in minutes after midnight. Supper runs until breakfast.
STARTS = {
    Queue.BREAKFAST: 5 * 60,
    Queue.LUNCH: 11 * 60,
    Queue.TEA: 15 * 60,
    Queue.DINNER: 17 * 60 + 30,
    Queue.SUPPER: 21 * 60 + 30,
}
MEALTIMES = tuple(STARTS)
DAY_STARTS = 5  # am, with breakfast, so the hours after midnight come last

PEAK_PERCENT = 80  # of the busiest hour in the week
DAYS_SHOWN = 2
REVIEWS_NEEDED = 3


def mealtime(hour: int) -> Queue:
    """The mealtime in which this hour starts, so 17 (5 pm to 6 pm) is Tea."""
    begun = [meal for meal, start in STARTS.items() if start <= hour * 60]
    return begun[-1] if begun else Queue.SUPPER  # before 5 am


def busiest_days(popular_times: Mapping[str, Mapping[str, int]]) -> list[str]:
    """Up to 2 days with their peak hours, busiest first, such as "Fri, lunch (12–2 pm)".

    `popular_times` is how busy each hour of each day is, from 0 to 100, as the scraper gives it. A
    day is as busy as its busiest hour. If two are the same, the one busier over the whole day comes
    first. A day with no peak hour is left out.
    """
    week = {
        day: {int(hour): busy for hour, busy in popular_times.get(day, {}).items()} for day in DAYS
    }
    busiest = max((busy for hours in week.values() for busy in hours.values()), default=0)
    if not busiest:
        return []
    peaks = {
        day: [hour for hour, busy in hours.items() if busy * 100 >= busiest * PEAK_PERCENT]
        for day, hours in week.items()
    }
    ranked = sorted(
        (day for day in DAYS if peaks[day]),
        key=lambda day: (max(week[day].values()), sum(week[day].values())),
        reverse=True,
    )
    return [f"{day[:3]}, {_describe(peaks[day])}" for day in ranked[:DAYS_SHOWN]]


def queue_mealtimes(topics: Iterable[Topics]) -> list[Queue]:
    """The mealtimes at which at least 3 of these reviews mention a queue or crowd."""
    mentions = Counter(queue for review in topics for queue in review.queues)
    return [meal for meal in MEALTIMES if mentions[meal] >= REVIEWS_NEEDED]


def _describe(peaks: Iterable[int]) -> str:
    """[12, 13, 19] becomes "lunch (12–2 pm) and dinner (7–8 pm)"."""
    in_order = sorted(peaks, key=_hours_into_day)
    *others, last = [
        f"{meal.lower()} ({', '.join(_spans(list(hours)))})"
        for meal, hours in groupby(in_order, mealtime)
    ]
    return f"{', '.join(others)} and {last}" if others else last


def _spans(hours: list[int]) -> list[str]:
    """[11, 12, 14] becomes ["11 am–1 pm", "2–3 pm"], joining hours that follow each other."""
    spans: list[list[int]] = []
    for hour in hours:
        if spans and hour == (spans[-1][-1] + 1) % 24:
            spans[-1].append(hour)
        else:
            spans.append([hour])
    return [_span(span[0], (span[-1] + 1) % 24) for span in spans]


def _span(start: int, end: int) -> str:
    """(12, 14) becomes "12–2 pm", and (11, 13) becomes "11 am–1 pm"."""
    half, end_half = ("am" if hour < 12 else "pm" for hour in (start, end))
    return f"{start % 12 or 12}{'' if half == end_half else f' {half}'}–{end % 12 or 12} {end_half}"


def _hours_into_day(hour: int) -> int:
    return (hour - DAY_STARTS) % 24
