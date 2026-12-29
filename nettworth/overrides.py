"""The owner's corrections in `overrides.yaml`, from `make review` or typed by hand (spec story 14).

The file is read again every time the app's data file is written, so a correction survives every
refresh. This reads and checks it. `corrections.py` applies it.
"""

import re
import sys
from collections.abc import Callable, Collection, Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml

from nettworth.aircon import Aircon, AirconSource
from nettworth.cdc_vouchers import Answer
from nettworth.hours import DAYS
from nettworth.menus import Charges, DishType, same_dish, to_cent
from nettworth.peak_times import DAYS_SHOWN, MEALTIMES
from nettworth.place_type import PlaceType
from nettworth.review_topics import Category, Queue
from nettworth.reviews import ReviewStore
from nettworth.spend import Source, band
from nettworth.station_walks import STATIONS_EACH, station_platforms

HIDDEN = "hidden in overrides.yaml"
ENTRY_KEYS = {"place_id", "name", "date", "hide", "change", "item"}
ITEM_KEYS = {"kind", "dishes", "data", "mark"}  # see review_items.py
LISTS = ("menu.dishes", "menu.promotions")  # corrected one dish at a time, by its name
BANDS = {band(Decimal(figure)) for figure in range(0, 101, 10)}
OPENING = re.compile(r"([01]\d|2[0-3]):([0-5]\d)-(([01]\d|2[0-3]):([0-5]\d)|24:00)")
# A day's peak times as `peak_times.py` writes them: "Fri, lunch (12–2 pm) and dinner (7–8 pm)"
_HOUR = r"(1[0-2]|[1-9])"
_SPAN = rf"{_HOUR}( [ap]m)?–{_HOUR} [ap]m"
_MEAL = rf"({'|'.join(MEALTIMES).lower()}) \({_SPAN}(, {_SPAN})*\)"
PEAK_DAY = re.compile(rf"({'|'.join(day[:3] for day in DAYS)}), {_MEAL}((, {_MEAL})* and {_MEAL})?")

Read = Callable[[Any], Any]  # turns what was typed into the value to use, or raises ValueError
Dishes = dict[str, dict[str, Any]]  # the changes to each dish or promotion, by its name


class _Loader(yaml.SafeLoader):
    """Refuses a key typed twice. YAML would use the last one and say nothing."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        keys = [self.construct_object(key, deep=True) for key, _ in node.value]
        for key in keys:
            if keys.count(key) > 1:
                raise yaml.constructor.ConstructorError(
                    None, None, f"{key} is there twice", node.start_mark
                )
        return super().construct_mapping(node, deep)


def _is_none(typed: Any) -> bool:
    return isinstance(typed, str) and typed.strip().casefold() == "none"


def _text(typed: Any) -> str:
    if not isinstance(typed, str) or not typed.strip():
        raise ValueError
    return typed.strip()


def _names(typed: Any) -> list[str]:
    """ "Laksa, Satay" or [Laksa, Satay]. "none" gives an empty list."""
    names = typed if isinstance(typed, list) else _text(typed).split(",")
    return [_text(name) for name in names if not _is_none(name)]


def _address(typed: Any) -> str:
    """YAML takes " #" as the start of a comment, so 7 Craig Rd, #01-01 is read as "7 Craig Rd,"."""
    if _text(typed).endswith(","):
        raise ValueError
    return _text(typed)


def _categories(typed: Any) -> list[Category]:
    return [Category(name) for name in _names(typed)]


def _yes_no(typed: Any) -> bool:
    if not isinstance(typed, bool):
        raise ValueError
    return typed


def _date_night(typed: Any) -> bool | None:
    """True, or None for no tag, because the app's data only ever says that a place has it."""
    return True if _yes_no(typed) else None


def _aircon(typed: Any) -> Aircon:
    """YAML reads Yes and No as true and false, unless they are in quotes."""
    if isinstance(typed, bool):
        return Aircon.YES if typed else Aircon.NO
    return Aircon(typed)


def _day(typed: Any) -> str:
    """YAML reads 2026-12-24 as a date, unless it is in quotes."""
    if isinstance(typed, datetime):  # it has a time as well
        raise ValueError
    return (typed if isinstance(typed, date) else date.fromisoformat(typed)).isoformat()


def _month(typed: Any) -> str:
    return _day(f"{_text(typed)}-01")[:7]


def _price(typed: Any) -> Decimal:
    price = to_cent(Decimal(str(typed)))
    if not price.is_finite() or price < 0:
        raise ValueError
    return price


def _link(typed: Any) -> str:
    if not re.fullmatch(r"https?://\S+", _text(typed)):
        raise ValueError
    return _text(typed)


def _band(typed: Any) -> str:
    written = _text(typed).replace("-", "–")  # the app's dash is hard to type
    if written not in BANDS:
        raise ValueError
    return written


def _opening(typed: Any) -> list[tuple[str, str]]:
    """ "11:00-14:30, 18:00-02:00", or "closed"."""
    if typed == "closed":
        return []
    found = [OPENING.fullmatch(times) for times in _names(typed)]
    if not found or not all(found):
        raise ValueError
    return [(f"{one[1]}:{one[2]}", one[3]) for one in found if one]


def _peak_days(typed: Any) -> list[str]:
    """One day, or a list of up to 2 different ones. "none" gives an empty list."""
    if _is_none(typed):
        return []
    days = [_text(day).replace("-", "–") for day in (typed if isinstance(typed, list) else [typed])]
    if not 1 <= len(days) <= DAYS_SHOWN or not all(map(PEAK_DAY.fullmatch, days)):
        raise ValueError
    if len({day[:3] for day in days}) < len(days):
        raise ValueError
    return days


def _mealtimes(typed: Any) -> list[Queue]:
    """In the order of the day, whatever order they are typed in."""
    mealtimes = {Queue(name) for name in _names(typed)}
    if Queue.NO_TIME in mealtimes:
        raise ValueError
    return [meal for meal in MEALTIMES if meal in mealtimes]


def _stations(typed: Any) -> list[dict[str, Any]]:
    """{Maxwell: 4, Telok Ayer: 6}, the minutes on foot from each. Shortest walk first."""
    if not isinstance(typed, dict) or not 1 <= len(typed) <= STATIONS_EACH:
        raise ValueError
    if not typed.keys() <= station_platforms().keys():
        raise ValueError
    minutes = {name: _number(0, 60, int)(walk) for name, walk in typed.items()}
    return [
        {"name": name, "walking_minutes": minutes[name]}
        for name in sorted(minutes, key=lambda name: minutes[name])
    ]


def _number(lowest: float, highest: float, kind: type = float) -> Read:
    def read(typed: Any) -> Any:
        whole = isinstance(typed, int) and not isinstance(typed, bool)
        if not (whole or (kind is float and isinstance(typed, float))):
            raise ValueError
        if not lowest <= typed <= highest:
            raise ValueError
        return typed

    return read


def _or_none(read: Read) -> Read:
    return lambda typed: None if _is_none(typed) else read(typed)


def _one_of(choices: type[StrEnum]) -> tuple[str, Read]:
    return f"one of {', '.join(choices)}", choices


TEXT = ("text", _text)
TEXT_OR_NONE = ('text, or "none"', _or_none(_text))
NAMES = ('names with commas between them, or "none"', _names)
YES_NO = ("true or false", _yes_no)
DATE = ("a date such as 2026-12-24", _day)
DATE_OR_NONE = ('a date such as 2026-12-24, or "none"', _or_none(_day))
LINK = ("a link that starts with https://", _link)
COUNT = ("a whole number from 0 to 1000", _number(0, 1000, int))
PRICE = ("a price in dollars, such as 8.50", _price)
HOURS = ('times such as 11:00-14:30, 18:00-02:00, or "closed"', _opening)

# Settings of a dish that are not fields of the app. "same_as" names another dish that this one is,
# so this row is left out while the other is on the menu.
DISH_SETTINGS = {"hide": YES_NO, "same_as": TEXT}

# Every field that can be corrected: what to type, and how it is read. The names are the ones in
# `public_fields.py`. The place's ID is not here, because it says which place is corrected.
CORRECTABLE: dict[str, tuple[str, Read]] = {
    "name": TEXT,
    "place_type": _one_of(PlaceType),
    "cuisines": NAMES,
    "categories": (f'any of {", ".join(Category)}, or "none"', _categories),
    # Only add the tag if reviews support it, because the app says it is "Based on what reviews say".
    "date_night": ("true if its reviews suggest a date night, or false for no tag", _date_night),
    "address": ('text, in quotes if it has a "#"', _address),
    "unit_number": TEXT_OR_NONE,
    "lat": ("a latitude in Singapore, such as 1.2804", _number(1.1, 1.5)),
    "lon": ("a longitude in Singapore, such as 103.8462", _number(103.5, 104.5)),
    "google_maps": LINK,
    "nearest_stations": (
        "1 or 2 stations with the minutes on foot from each, such as {Maxwell: 4, Telok Ayer: 6}",
        _stations,
    ),
    **{f"hours.{day.lower()}": HOURS for day in DAYS},
    "basics_updated": DATE,
    "reviews_plus.rating": ('a number from 1 to 5, or "none"', _or_none(_number(1, 5))),
    "reviews_plus.counted": ("a whole number from 0 to 50", _number(0, 50, int)),
    "reviews_plus.oldest": DATE_OR_NONE,
    "reviews_plus.newest": DATE_OR_NONE,
    "reviews_plus.freebies_for_reviews": YES_NO,
    "reviews_plus.order_this": NAMES,
    "reviews_plus.maybe_skip": NAMES,
    "reviews_plus.updated": DATE,
    "menu.dishes.name": TEXT,
    "menu.dishes.description": TEXT_OR_NONE,
    "menu.dishes.type": _one_of(DishType),
    "menu.dishes.nett_price": PRICE,
    "menu.dishes.estimated": YES_NO,
    "menu.charges": _one_of(Charges),
    "menu.photo_posted": DATE_OR_NONE,
    "menu.website": (f'{LINK[0]}, or "none"', _or_none(_link)),
    "menu.promotions.name": TEXT,
    "menu.promotions.description": TEXT_OR_NONE,
    "menu.promotions.nett_price": PRICE,
    "menu.promotions.estimated": YES_NO,
    "menu.promotions.month": ('a month such as 2026-11, or "none"', _or_none(_month)),
    "menu.updated": DATE,
    "spend.band": ('a band such as "$10-20", or "none"', _or_none(_band)),
    "spend.estimated": YES_NO,
    "spend.source": _one_of(Source),
    "spend.may_have_changed": YES_NO,
    "spend.updated": DATE,
    "aircon.answer": (_one_of(Aircon)[0], _aircon),
    "aircon.review_count": COUNT,
    "aircon.photo_count": COUNT,
    "aircon.source": (f'{_one_of(AirconSource)[0]}, or "none"', _or_none(AirconSource)),
    "aircon.updated": DATE,
    "cdc_vouchers.answer": _one_of(Answer),
    "cdc_vouchers.review_count": COUNT,
    "cdc_vouchers.date": DATE_OR_NONE,
    "peak_times.busiest": (
        'a day such as Fri, lunch (12-2 pm) and dinner (7-8 pm), a list of 2 days, or "none"',
        _peak_days,
    ),
    "peak_times.queue_mealtimes": (f'any of {", ".join(MEALTIMES)}, or "none"', _mealtimes),
    "peak_times.updated": DATE,
}


def load_entries(file: Path) -> list[Any]:
    """The entries as they are written, not checked. Stops the program if it cannot be read."""
    try:
        text = file.read_text(encoding="utf-8") if file.exists() else ""
        entries = parse(text)
    except (yaml.YAMLError, TypeError, ValueError) as error:  # such as 30 February
        sys.exit(f"{file.name} cannot be read. Correct it, then run this again.\n{error}")
    if not isinstance(entries, list | None):
        sys.exit(f'{file.name} must be a list, with a "-" before each entry.')
    return entries or []


def parse(text: str) -> Any:
    return yaml.load(text, _Loader)


class Overrides:
    """Read once, when made. Stops the program with every mistake in the file, if there are any."""

    def __init__(self, file: Path) -> None:
        self._file = file
        self._changes: dict[str, dict[str, Any]] = {}  # by place ID, then field
        self._hide: dict[str, bool] = {}
        self._mistakes: list[str] = []
        for entry in load_entries(file):
            self._read(entry)
        self._stop_if_mistaken()

    def changes(self, place_id: str) -> dict[str, Any]:
        """The new value of each corrected field of this place."""
        return self._changes.get(place_id, {})

    def hides(self, place_id: str) -> bool:
        return self._hide.get(place_id) is True

    def shows(self, place_id: str) -> bool:
        """Whether the owner shows this place even if the refresh's own checks hide it."""
        return self._hide.get(place_id) is False

    def hidden(self, places: Iterable[str], found: Mapping[str, str]) -> dict[str, str]:
        """Which of these places must not be shown, with the reason.

        `found` is what the refresh's own checks hid. "hide: false" shows such a place anyway.
        """
        reasons = {one: HIDDEN if self.hides(one) else found.get(one) for one in places}
        return {
            one: why for one, why in reasons.items() if why and not self.shows(one)
        }

    def check(self, listed: Collection[str], reviews: ReviewStore) -> None:
        """Stop if a place was never seen.

        A place with stored reviews was seen before, even if Google no longer lists it.
        """
        for one in self._places():
            if one not in listed and not reviews.reviews(one):
                self._mistakes.append(
                    f"{one}: no place has this ID. Copy it from the end of the place's address in "
                    "the app. If it was right before, Google has given the place a new one"
                )
        self._stop_if_mistaken()

    def not_shown(self, shown: Collection[str]) -> list[str]:
        """The places with corrections that nobody can see."""
        return [one for one in self._places() if one not in shown and not self.hides(one)]

    def _places(self) -> list[str]:
        return list(dict.fromkeys([*self._changes, *self._hide]))

    def _read(self, entry: Any) -> None:
        if not isinstance(entry, dict) or not isinstance(entry.get("place_id"), str):
            self._mistakes.append(f"{entry}: an entry needs a place_id")
            return
        place_id = entry["place_id"]
        wrong = [f"there is no setting called {key}" for key in entry.keys() - ENTRY_KEYS]
        try:
            _day(entry.get("date"))
        except (TypeError, ValueError):
            wrong.append(f"date must be {DATE[0]}, the day of the correction")
        if place_id in self._hide and "hide" in entry:
            wrong.append("hide is set twice")
        elif "hide" in entry:
            self._hide[place_id] = _value(YES_NO, "hide", entry["hide"], wrong)
        item = entry.get("item")
        if item is not None and not (isinstance(item, dict) and item.keys() <= ITEM_KEYS):
            wrong.append("item is written by `make review`. Delete the entry to undo the answer")
        change = entry.get("change")
        # An answer may change nothing, such as "these are two dishes".
        if not isinstance(change, dict | None) or not (change or "hide" in entry or item):
            wrong.append('it needs "hide:", or fields under "change:"')
        else:
            changes = self._changes.setdefault(place_id, {}) if change else {}
            for field, typed in (change or {}).items():
                if field in LISTS:
                    _read_dishes(field, typed, changes.setdefault(field, {}), wrong)
                elif field in changes:
                    wrong.append(f"{field} is corrected twice")
                elif str(field).rpartition(".")[0] in LISTS:
                    wrong.append(f"there is no field called {field}. Put it under the dish's name")
                else:
                    changes[field] = _read_field(field, field, typed, wrong)
        self._mistakes += [f"{place_id}: {one}" for one in wrong]

    def _stop_if_mistaken(self) -> None:
        if self._mistakes:
            heading = f"Correct {self._file.name}, then run this again:"
            sys.exit("\n  ".join([heading, *self._mistakes]))


def _read_field(field: str, shown_as: str, typed: Any, wrong: list[str]) -> Any:
    """The value to use. Adds to `wrong` if there is no such field, or it cannot have this value."""
    if field in CORRECTABLE:
        return _value(CORRECTABLE[field], shown_as, typed, wrong)
    wrong.append(f"there is no field called {shown_as}")


def _value(kind: tuple[str, Read], shown_as: str, typed: Any, wrong: list[str]) -> Any:
    expected, read = kind
    try:
        return read(typed)
    except (InvalidOperation, TypeError, ValueError):
        wrong.append(f"{shown_as} must be {expected}, not {typed!r}")


def _read_dishes(field: str, typed: Any, dishes: Dishes, wrong: list[str]) -> None:
    """Add the changes to each dish to `dishes`, which has the ones from earlier entries. Two entries
    can correct one dish, but not the same field of it."""
    if not isinstance(typed, dict) or not all(isinstance(one, dict) for one in typed.values()):
        wrong.append(f"{field} must be dish names, each with its own fields")
        return
    here: set[Any] = set()
    for name, changes in typed.items():
        dish = same_dish(str(name))
        if dish in here:
            wrong.append(f"{field} {name} is corrected twice")
        here.add(dish)
        known = next((one for one in dishes if same_dish(one) == dish), str(name))
        fields = dishes.setdefault(known, {})
        for key, value in changes.items():
            shown_as = f"{field} {name} {key}"
            if key in fields:
                wrong.append(f"{shown_as} is corrected twice")
            fields[key] = (
                _value(DISH_SETTINGS[key], shown_as, value, wrong)
                if key in DISH_SETTINGS
                else _read_field(f"{field}.{key}", shown_as, value, wrong)
            )
