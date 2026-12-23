"""Opening hours: turns Google's wording into times the app can compare (spec story 9)."""

import re
from collections.abc import Mapping, Sequence

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
TIMES = re.compile(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?\s*–\s*(\d{1,2})(?::(\d\d))?\s*(am|pm)")

# Opening and closing times on the 24-hour clock. If the closing time is not later than the opening
# time, the place closes the next day: ("18:00", "02:00").
Times = tuple[str, str]
Hours = dict[str, list[Times]]  # by day, from "monday". An empty list means closed that day.


def opening_hours(written: Mapping[str, Sequence[str]]) -> Hours | None:
    """The hours for all seven days, or None ("Unknown") if any day is missing or unclear."""
    hours: Hours = {}
    for day in DAYS:
        times = _read_day(written.get(day, ()))
        if times is None:
            return None
        hours[day.lower()] = times
    return hours


def _read_day(written: Sequence[str]) -> list[Times] | None:
    if list(written) == ["Closed"]:
        return []
    if list(written) == ["Open 24 hours"]:
        return [("00:00", "24:00")]
    found = [TIMES.fullmatch(text) for text in written]
    times = [_read_times(match) for match in found if match]
    return times if times and len(times) == len(written) else None


def _read_times(match: re.Match[str]) -> Times:
    hour, minute, half, closing_hour, closing_minute, closing_half = match.groups()
    # "5:30–11 pm" gives "pm" once, for both times.
    return (
        _on_24_hour_clock(hour, minute, half or closing_half),
        _on_24_hour_clock(closing_hour, closing_minute, closing_half),
    )


def _on_24_hour_clock(hour: str, minute: str | None, half: str) -> str:
    return f"{int(hour) % 12 + (12 if half == 'pm' else 0):02}:{minute or '00'}"
