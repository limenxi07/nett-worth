"""Seam: opening hours as Google writes them in, times for each day out."""

import pytest

from nettworth.hours import DAYS, opening_hours

NARROW_SPACE = "\u202f"  # Google puts this before "am" and "pm"


def week(*monday: str) -> dict[str, list[str]]:
    """Closed all week, apart from Monday."""
    return {**{day: ["Closed"] for day in DAYS}, "Monday": list(monday)}


@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ("8:30 am–8 pm", ("08:30", "20:00")),
        (f"8:30{NARROW_SPACE}am–8{NARROW_SPACE}pm", ("08:30", "20:00")),
        ("12–3 pm", ("12:00", "15:00")),  # one "pm" covers both times
        ("5:30–11 pm", ("17:30", "23:00")),
        ("7–11 am", ("07:00", "11:00")),
        ("5:30 pm–12 am", ("17:30", "00:00")),  # closes at midnight
        ("6 pm–2:30 am", ("18:00", "02:30")),  # closes after midnight
        ("12–5 am", ("00:00", "05:00")),
        ("Open 24 hours", ("00:00", "24:00")),
    ],
)
def test_reads_each_way_google_writes_a_time(written: str, expected: tuple[str, str]) -> None:
    hours = opening_hours(week(written))
    assert hours is not None
    assert hours["monday"] == [expected]


def test_a_day_can_be_closed_or_open_twice() -> None:
    hours = opening_hours(week("11 am–3 pm", "5:30–7:30 pm"))
    assert hours is not None
    assert hours["monday"] == [("11:00", "15:00"), ("17:30", "19:30")]
    assert hours["tuesday"] == []


def test_days_are_listed_from_monday() -> None:
    hours = opening_hours(dict(reversed(week("Closed").items())))
    assert hours is not None
    assert list(hours)[0] == "monday" and list(hours)[-1] == "sunday"


@pytest.mark.parametrize(
    "written",
    [{}, {"Monday": ["9 am–5 pm"]}, week("By appointment"), week("Closed", "9 am–5 pm"), week()],
    ids=["missing", "only one day", "not a time", "closed and open", "nothing for a day"],
)
def test_hours_that_cannot_be_read_in_full_are_unknown(written: dict[str, list[str]]) -> None:
    assert opening_hours(written) is None
