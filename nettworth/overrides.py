"""The owner's corrections, typed by hand in `overrides.yaml` (spec story 14).

The file is read again every time the app's data file is written, so a correction survives every
refresh. Corrected charges, dishes and place types are used before nett prices and typical spend
are worked out. Any other field simply replaces what was found.
"""

import re
import sys
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import replace
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml

from nettworth.hours import DAYS
from nettworth.menu_store import PlaceMenu
from nettworth.menus import (
    Charges,
    Dish,
    DishType,
    Promotion,
    Rates,
    same_dish,
    to_cent,
    with_charges,
)
from nettworth.place_type import PlaceType
from nettworth.review_topics import Category
from nettworth.spend import Source, band, typical_spend

HIDDEN = "hidden in overrides.yaml"
ENTRY_KEYS = {"place_id", "name", "date", "hide", "change"}
LISTS = ("menu.dishes", "menu.promotions")  # corrected one dish at a time, by its name
# `publish` uses these before it works out the other fields.
USED_EARLY = {"cuisines", "place_type", "menu.charges", *LISTS}
BANDS = {band(Decimal(figure)) for figure in range(0, 101, 10)}
OPENING = re.compile(r"([01]\d|2[0-3]):([0-5]\d)-(([01]\d|2[0-3]):([0-5]\d)|24:00)")

Read = Callable[[Any], Any]  # turns what was typed into the value to use, or raises ValueError


def _text(typed: Any) -> str:
    if not isinstance(typed, str) or not typed.strip():
        raise ValueError
    return typed.strip()


def _names(typed: Any) -> list[str]:
    """ "Laksa, Satay" or [Laksa, Satay]. "none" gives an empty list."""
    names = typed if isinstance(typed, list) else _text(typed).split(",")
    return [] if typed == "none" else [_text(name) for name in names]


def _categories(typed: Any) -> list[Category]:
    return [Category(name) for name in _names(typed)]


def _yes_no(typed: Any) -> bool:
    if not isinstance(typed, bool):
        raise ValueError
    return typed


def _day(typed: Any) -> str:
    """YAML reads 2026-12-24 as a date, unless it is in quotes."""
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
    return lambda typed: None if typed == "none" else read(typed)


def _one_of(choices: type[StrEnum]) -> tuple[str, Read]:
    return f"one of {', '.join(choices)}", choices


TEXT = ("text", _text)
TEXT_OR_NONE = ('text, or "none"', _or_none(_text))
NAMES = ('names with commas between them, or "none"', _names)
YES_NO = ("true or false", _yes_no)
DATE = ("a date such as 2026-12-24", _day)
DATE_OR_NONE = ('a date such as 2026-12-24, or "none"', _or_none(_day))
LINK = ("a link that starts with https://", _link)
PRICE = ("a price in dollars, such as 8.50", _price)
HOURS = ('times such as 11:00-14:30, 18:00-02:00, or "closed"', _opening)

# Every field that can be corrected: what to type, and how it is read. The names are the ones in
# `public_fields.py`. The place's ID is not here, because it says which place is corrected.
CORRECTABLE: dict[str, tuple[str, Read]] = {
    "name": TEXT,
    "place_type": _one_of(PlaceType),
    "cuisines": NAMES,
    "categories": (f'any of {", ".join(Category)}, or "none"', _categories),
    "address": TEXT,
    "unit_number": TEXT_OR_NONE,
    "lat": ("a latitude in Singapore, such as 1.2804", _number(1.1, 1.5)),
    "lon": ("a longitude in Singapore, such as 103.8462", _number(103.5, 104.5)),
    "google_maps": LINK,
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
}


class Overrides:
    """Read once, when made. Stops the program with every mistake in the file, if there are any."""

    def __init__(self, file: Path) -> None:
        self._file = file
        self._changes: dict[str, dict[str, Any]] = {}  # by place ID, then field
        self._hide: dict[str, bool] = {}
        self._mistakes: list[str] = []
        try:
            entries = yaml.safe_load(file.read_text(encoding="utf-8")) if file.exists() else None
        except yaml.YAMLError as error:
            sys.exit(f"{file.name} cannot be read. Correct it, then run this again.\n{error}")
        if not isinstance(entries, list | None):
            sys.exit(f'{file.name} must be a list, with a "-" before each entry.')
        for entry in entries or []:
            self._read(entry)
        self._stop_if_mistaken()

    def changes(self, place_id: str) -> dict[str, Any]:
        """The new value of each corrected field of this place."""
        return self._changes.get(place_id, {})

    def hides(self, place_id: str) -> bool:
        return self._hide.get(place_id) is True

    def hidden(self, places: Iterable[str], found: Mapping[str, str]) -> dict[str, str]:
        """Which of these places must not be shown, with the reason.

        `found` is what the refresh's own checks hid. "hide: false" shows such a place anyway.
        """
        reasons = {one: HIDDEN if self.hides(one) else found.get(one) for one in places}
        return {
            one: why for one, why in reasons.items() if why and self._hide.get(one) is not False
        }

    def check(self, is_known: Callable[[str], bool], has_cuisine: Collection[str]) -> None:
        """Stop if a place was never seen, or has a cuisine in `cuisine_review.yaml` as well."""
        for one in self._places():
            if not is_known(one):
                self._mistakes.append(
                    f"{one}: no place has this ID. Copy it from the end of the place's address in "
                    "the app. If it was right before, Google has given the place a new one"
                )
            if "cuisines" in self.changes(one) and one in has_cuisine:
                self._mistakes.append(
                    f"{one}: its cuisines are also in cuisine_review.yaml. Delete one of the two"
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
        if "hide" in entry:
            if not isinstance(entry["hide"], bool):
                wrong.append("hide must be true or false")
            elif place_id in self._hide:
                wrong.append("hide is set twice")
            else:
                self._hide[place_id] = entry["hide"]
        change = entry.get("change")
        if not isinstance(change, dict | None) or not (change or "hide" in entry):
            wrong.append('it needs "hide:", or fields under "change:"')
        else:
            changes = self._changes.setdefault(place_id, {}) if change else {}
            for field, typed in (change or {}).items():
                if field in changes:
                    wrong.append(f"{field} is corrected twice")
                elif field in LISTS:
                    changes[field] = _read_dishes(field, typed, wrong)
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
    if field not in CORRECTABLE:
        wrong.append(f"there is no field called {shown_as}")
        return None
    expected, read = CORRECTABLE[field]
    try:
        return read(typed)
    except (InvalidOperation, TypeError, ValueError):
        wrong.append(f"{shown_as} must be {expected}, not {typed!r}")
        return None


def _read_dishes(field: str, typed: Any, wrong: list[str]) -> dict[str, dict[str, Any]]:
    """The changes to each dish, by its name on the menu."""
    if not isinstance(typed, dict) or not all(isinstance(one, dict) for one in typed.values()):
        wrong.append(f"{field} must be dish names, each with its own fields")
        return {}
    dishes: dict[str, dict[str, Any]] = {}
    for name, changes in typed.items():
        dishes[str(name)] = {
            key: _yes_no_or_wrong(f"{field} {name} hide", value, wrong)
            if key == "hide"
            else _read_field(f"{field}.{key}", f"{field} {name} {key}", value, wrong)
            for key, value in changes.items()
        }
    return dishes


def _yes_no_or_wrong(shown_as: str, typed: Any, wrong: list[str]) -> bool:
    if not isinstance(typed, bool):
        wrong.append(f"{shown_as} must be true or false")
    return typed is True


def correct_menu(
    saved: PlaceMenu | None,
    changes: Mapping[str, Any],
    place_type: PlaceType,
    google_range: str,
    rates: Rates,
) -> tuple[PlaceMenu | None, list[str]]:
    """The menu and typical spend with these corrections, and which corrections had no effect.

    Charges come first, so that a corrected nett price is not charged again.
    """
    asked = [field for field in ("menu.charges", *LISTS) if field in changes]
    if not saved or not saved.menu or not (asked or "place_type" in changes):
        return saved, asked
    menu = saved.menu
    charges = changes.get("menu.charges")
    unstated = menu.charges in (Charges.ASSUMED_NETT, Charges.ESTIMATED)
    if not charges and unstated and "place_type" in changes:
        # What charges are taken to be, if a menu does not mention them, depends on the type.
        hawker = place_type is PlaceType.HAWKER
        charges = Charges.ASSUMED_NETT if hawker else Charges.ESTIMATED
    if charges and charges is not menu.charges:
        menu = with_charges(menu, charges, rates)

    ignored: list[str] = []
    dishes = []
    for dish, change in _matched("menu.dishes", menu.dishes, _dish_name, changes, ignored):
        if not change.get("hide"):
            dishes.append(_corrected(dish, change))
    promotions = []
    for one, change in _matched(
        "menu.promotions", menu.promotions, _promotion_name, changes, ignored
    ):
        if not change.get("hide"):
            posted = change.get("month", one.posted)
            promotions.append(Promotion(_corrected(one.dish, change), posted))
    menu = replace(menu, dishes=tuple(dishes), promotions=tuple(promotions))
    spend = typical_spend(menu, google_range, place_type)
    return replace(saved, menu=menu, spend=spend, place_type=place_type), ignored


def _dish_name(dish: Dish) -> str:
    return dish.name


def _promotion_name(promotion: Promotion) -> str:
    return promotion.dish.name


def _matched[T](
    field: str,
    found: Iterable[T],
    name: Callable[[T], str],
    changes: Mapping[str, Any],
    ignored: list[str],
) -> list[tuple[T, dict[str, Any]]]:
    """Each dish with its changes, if any. Names match whatever their capitals and word order."""
    typed = changes.get(field, {})
    by_name = {same_dish(one): change for one, change in typed.items()}
    matched = [(one, by_name.get(same_dish(name(one)), {})) for one in found]
    names = {same_dish(name(one)) for one, _ in matched}
    ignored += [f"{field} {one}" for one in typed if same_dish(one) not in names]
    return matched


def _corrected(dish: Dish, change: Mapping[str, Any]) -> Dish:
    fields = {key: change[key] for key in ("name", "description", "type") if key in change}
    if "nett_price" in change:
        price = change["nett_price"]  # the owner's own figure, so it is not an estimate
        fields |= {"nett": price, "printed": price, "nett_without_charges": None}
    dish = replace(dish, **fields)
    if "estimated" in change:
        dish = replace(dish, nett_without_charges=dish.printed if change["estimated"] else None)
    return dish


def correct_row(row: dict[str, Any], changes: Mapping[str, Any]) -> list[str]:
    """Replace fields of a place in the app's data file. Returns those that had no effect.

    A field in a group that is Unknown, such as one day's hours, cannot be shown by itself. The
    group is filled in only if all of its fields are given.
    """
    ignored = []
    for field, value in changes.items():
        if field in USED_EARLY:
            continue
        group, _, name = field.rpartition(".")
        if group and row[group] is None:
            whole = {one for one in CORRECTABLE if one.startswith(f"{group}.")}
            row[group] = {} if whole <= changes.keys() else None
        inside = row[group] if group else row
        if inside is None or (group == "menu" and not inside["dishes"]):
            ignored.append(field)
        else:
            inside[name] = value
    return ignored
