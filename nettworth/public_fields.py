"""The one list of every field of a place, and the check that keeps Internal ones private.

`npm run build` runs this file on the finished site, so a build with an Internal field, or a field
nobody has listed, fails (spec 6.4 and 6.14).
"""

import json
import re
import sys
from collections.abc import Iterator
from enum import StrEnum
from pathlib import Path
from typing import Any

from nettworth.hours import DAYS


class Visibility(StrEnum):
    SHOWN = "Shown"  # in the app and public data
    INTERNAL = "Internal"  # in SQLite only


SHOWN, INTERNAL = Visibility.SHOWN, Visibility.INTERNAL

# In the order of the table in spec 6.14. A dot means "inside": hours.monday is in hours.
FIELDS: dict[str, Visibility] = {
    # Basics
    "id": SHOWN,  # Google's ID for the place, which is also in its Google Maps link
    "name": SHOWN,
    "place_type": SHOWN,
    "cuisines": SHOWN,
    "categories": SHOWN,
    "date_night": SHOWN,
    "date_night_reviews": INTERNAL,
    "address": SHOWN,
    "unit_number": SHOWN,  # also in the address, but easier to compare on its own
    "lat": SHOWN,
    "lon": SHOWN,
    "google_maps": SHOWN,
    "nearest_stations.name": SHOWN,
    "nearest_stations.walking_minutes": SHOWN,
    **{f"hours.{day.lower()}": SHOWN for day in DAYS},
    "basics_updated": SHOWN,
    # Reviews+
    "reviews_plus.rating": SHOWN,
    "reviews_plus.counted": SHOWN,
    "reviews_plus.oldest": SHOWN,
    "reviews_plus.newest": SHOWN,
    "reviews_plus.freebies_for_reviews": SHOWN,
    "reviews_plus.order_this": SHOWN,
    "reviews_plus.maybe_skip": SHOWN,
    "reviews_plus.updated": SHOWN,
    "exclusion_tallies": INTERNAL,
    "dish_mention_counts": INTERNAL,
    # Menu
    "menu.dishes.name": SHOWN,
    "menu.dishes.description": SHOWN,
    "menu.dishes.type": SHOWN,
    "menu.dishes.nett_price": SHOWN,
    "menu.dishes.estimated": SHOWN,
    "menu.dishes.printed_price": INTERNAL,
    "menu.dishes.price_without_charges": INTERNAL,
    "menu.charges": SHOWN,
    "menu.photo_posted": SHOWN,
    "menu.website": SHOWN,
    "menu.promotions.name": SHOWN,
    "menu.promotions.description": SHOWN,
    "menu.promotions.nett_price": SHOWN,
    "menu.promotions.estimated": SHOWN,
    "menu.promotions.month": SHOWN,
    "menu.promotions.printed_price": INTERNAL,
    "menu.promotions.price_without_charges": INTERNAL,
    "menu.updated": SHOWN,
    # Spend
    "spend.band": SHOWN,
    "spend.estimated": SHOWN,
    "spend.exact_spend": INTERNAL,
    "spend.source": SHOWN,
    "spend.may_have_changed": SHOWN,
    "spend.updated": SHOWN,
    # Practical
    "aircon.answer": SHOWN,
    "aircon.review_count": SHOWN,
    "aircon.photo_count": SHOWN,  # not "photos", which private_fields.py refuses
    "aircon.source": SHOWN,
    "aircon.updated": SHOWN,
    "cdc_vouchers.answer": SHOWN,
    "cdc_vouchers.review_count": SHOWN,
    "cdc_vouchers.date": SHOWN,
    "peak_times.busiest": SHOWN,
    "peak_times.queue_mealtimes": SHOWN,
    "peak_times.updated": SHOWN,
}
SCHEMA = "schema.json"  # describes places.json, so its own fields are the ones it describes
# The travel time table is not about places, so it has its own list.
TRAVEL_TABLE = "stations.json"
TRAVEL_TABLE_FIELDS = {"stations.name", "stations.lat", "stations.lon", "minutes"}
INTERNAL_NAMES = {
    field.split(".")[-1] for field, visibility in FIELDS.items() if visibility is INTERNAL
}
REVIEW_SCREEN = "/review-api/"  # in `make review`'s page, which is only for the owner's computer
CODE = {".js", ".css", ".html", ".txt"}


def main() -> None:
    folder = Path(sys.argv[1])
    found = problems(folder)
    if found:
        sys.exit("\n".join(["These must not be public:", *found]))
    print(f"Every field in {folder} is marked Shown.")


def problems(folder: Path) -> list[str]:
    """What is wrong with the files in this folder, if they were made public."""
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    found = [] if files else [f"{folder} has no files to check"]
    for path in files:
        name = path.relative_to(folder)
        if path.name == SCHEMA:
            text = path.read_text(encoding="utf-8")
            described = [one.removeprefix("places.") for one in schema_fields(json.loads(text))]
            wrong = [(one, problem) for one in described if (problem := _problem(one, False))]
            found += [f"{name}: {one or 'the file'} is {problem}" for one, problem in wrong]
            found += [f"{name}: names {one}, an Internal field" for one in _internal_names_in(text)]
        elif path.suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            for field, empty in sorted(set(_fields(data))):
                if path.name == TRAVEL_TABLE and field in TRAVEL_TABLE_FIELDS:
                    continue
                if problem := _problem(field.removeprefix("places."), empty):
                    found.append(f"{name}: {field} is {problem}")
        elif path.suffix in CODE:
            text = path.read_text(encoding="utf-8")
            found += [f"{name}: {one} is an Internal field" for one in _internal_names_in(text)]
            if REVIEW_SCREEN in text:
                found.append(f"{name}: has part of the review screen")
        else:  # such as a photo or database. Add its type here only with a way to check it.
            found.append(f"{name}: files of this type are not checked, so cannot be public")
    return found


def schema_fields(schema: dict[str, Any], path: str = "") -> Iterator[str]:
    """The path of every field a JSON Schema describes, such as "places.hours.monday"."""
    if "properties" in schema:
        for name, inside in schema["properties"].items():
            yield from schema_fields(inside, f"{path}.{name}" if path else name)
    elif "items" in schema:
        yield from schema_fields(schema["items"], path)
    else:
        yield path


def _internal_names_in(text: str) -> list[str]:
    return [one for one in sorted(INTERNAL_NAMES) if re.search(rf"\b{one}\b", text)]


def _problem(field: str, empty: bool) -> str | None:
    if FIELDS.get(field) is SHOWN:
        return None
    if any(f"{field}.".startswith(f"{one}.") for one in FIELDS if FIELDS[one] is INTERNAL):
        return "an Internal field"
    # A group can have nothing in it, such as "hours" when they are Unknown.
    if empty and any(one.startswith(f"{field}.") for one in FIELDS):
        return None
    return "not on the list in public_fields.py"


def _fields(value: Any, path: str = "") -> Iterator[tuple[str, bool]]:
    """The path of every value, such as "places.hours.monday", and whether it is empty.

    Positions in lists are left out.
    """
    if isinstance(value, dict) and value:
        for key, inside in value.items():
            yield from _fields(inside, f"{path}.{key}" if path else key)
    elif isinstance(value, list) and value:
        for item in value:
            yield from _fields(item, path)
    else:
        yield path, value in (None, [], {})


if __name__ == "__main__":
    main()
