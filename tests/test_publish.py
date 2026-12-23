"""Seam: a whole `make places` run, from an invented database to the file the app reads."""

import json
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nettworth.cuisines import CuisineRules
from nettworth.label_store import LabelStore
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import Charges, Dish, DishType, Kind, Menu
from nettworth.place_type import PlaceType
from nettworth.public_fields import problems
from nettworth.publish import publish
from nettworth.review_topics import Category, Topics
from nettworth.reviews import Review, ReviewStore
from nettworth.reviews_plus import Label
from nettworth.store import ListingStore
from tests.test_store import row, write

RULES = CuisineRules({}, {"Teochew": "Chinese"}, frozenset({"Chinese"}), frozenset())
TRIAL = {"id-1": "Test Food Centre"}  # place ID to hawker centre


class Data:
    """An invented database and the file made from it."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.database = folder, folder / "test.sqlite"
        self.output = folder / "public" / "places.json"

    def listings(self, *rows: dict[str, Any]) -> None:
        file = write(self.folder / "raw.jsonl", *rows)
        ListingStore(self.database).replace_from([file], date(2026, 12, 23))

    def review(self, number: int, label: Label, topics: Topics) -> None:
        review = Review(f"r{number}", "id-1", f"2026-12-{number:02}", 5, "REVIEW", "", "en", ())
        reviews = ReviewStore(self.database)
        reviews.save_reviews([review])
        reviews.save_labels([(review.review_id, label, "")])
        LabelStore(self.database).save_topics([(review.review_id, "id-1", topics, "")])

    def publish(self, places: dict[str, str | None] | None = None) -> list[dict[str, Any]]:
        publish(places or dict(TRIAL), self.database, RULES, self.output)
        found: list[dict[str, Any]] = json.loads(self.output.read_text())["places"]
        return found


@pytest.fixture
def data(tmp_path: Path) -> Data:
    return Data(tmp_path)


def test_publishes_the_basics_of_a_place(data: Data) -> None:
    week = {day: ["Closed"] for day in ("Tuesday", "Wednesday", "Thursday", "Friday")}
    week |= {"Monday": ["9 am–2:30 pm"], "Saturday": ["6 pm–1 am"], "Sunday": ["Closed"]}
    data.listings(row(open_hours=week, address="7 Test Rd, #01-01 Test Noodles, Singapore 069111"))
    [place] = data.publish()
    assert place == {
        "id": "id-1",
        "name": "Test Noodles",
        "place_type": "Hawker",
        "cuisines": None,
        "categories": [],
        "address": "7 Test Rd, #01-01, Singapore 069111",
        "unit_number": "#01-01",
        "lat": 1.2793,
        "lon": 103.8467,
        "google_maps": "https://www.google.com/maps/search/?api=1&query=Test+Noodles"
        "&query_place_id=id-1",
        "hours": {
            "monday": [["09:00", "14:30"]],
            "tuesday": [],
            "wednesday": [],
            "thursday": [],
            "friday": [],
            "saturday": [["18:00", "01:00"]],
            "sunday": [],
        },
        "basics_updated": "2026-12-23",
    }


def test_missing_hours_are_unknown(data: Data) -> None:
    data.listings(row(open_hours=None))
    assert data.publish()[0]["hours"] is None


def test_only_counted_reviews_decide_cuisines_and_categories(data: Data) -> None:
    data.listings(row())
    says = Topics(cuisines=("Teochew",), categories=(Category.DESSERTS,))
    for number in (1, 2):
        data.review(number, Label.COUNTED, says)
    data.review(3, Label.FREEBIE, says)
    assert (data.publish()[0]["cuisines"], data.publish()[0]["categories"]) == (None, [])

    data.review(4, Label.COUNTED, says)
    [place] = data.publish()
    assert place["cuisines"] == ["Chinese", "Teochew"]
    assert place["categories"] == ["Desserts"]


def test_the_menu_can_give_a_category(data: Data) -> None:
    data.listings(row())
    beers = tuple(
        Dish(name, DishType.DRINK, (Kind.ALCOHOL,), Decimal(9), Decimal(9), None)
        for name in ("Ale", "Lager", "Stout", "Porter", "Pilsner")
    )
    menu = Menu(beers, Charges.ASSUMED_NETT, None, None)
    MenuStore(data.database).save_menu("id-1", PlaceMenu(PlaceType.HAWKER, menu, None, "2026"))
    assert data.publish()[0]["categories"] == ["Drinks"]


def test_nothing_internal_is_published(data: Data) -> None:
    data.listings(row())
    data.review(1, Label.COUNTED, Topics())
    data.publish()
    assert problems(data.output.parent) == []
    assert "REVIEW" not in data.output.read_text()


def test_new_cuisines_are_listed_for_checking(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row(categories=["Basque restaurant"]))
    assert data.publish()[0]["cuisines"] == ["Basque"]
    assert "Basque (Test Noodles)" in capsys.readouterr().out


def test_closed_businesses_are_left_out(data: Data) -> None:
    data.listings(row(), row(place_id="id-2", status="CLOSED"))
    places = data.publish({"id-1": None, "id-2": None})
    assert [place["id"] for place in places] == ["id-1"]


def test_a_place_with_no_listing_stops_the_run_and_keeps_the_old_file(data: Data) -> None:
    data.listings(row())
    data.publish()
    before = data.output.read_text()
    with pytest.raises(SystemExit, match="id-9"):
        data.publish({"id-9": None})
    assert data.output.read_text() == before


def test_a_listing_stored_before_dates_were_kept_stops_the_run(data: Data) -> None:
    data.listings(row())
    with sqlite3.connect(data.database) as database:
        database.execute("UPDATE listings SET data = json_remove(data, '$.collected')")
    with pytest.raises(SystemExit, match="id-1"):
        data.publish()


@pytest.mark.parametrize(
    ("name", "address", "expected"),
    [
        # Google writes the name after the unit number.
        ("Tian", "1 St, #B1 - 03 Tian, A Tower, Singapore 0", "1 St, #B1 - 03, A Tower, Singapore 0"),
        ("Tian", "1 St, Tian, Singapore 0", "1 St, Singapore 0"),
        ("Tian @ A, B", "1 St, Level 6 Tian @ A, B, Singapore 0", "1 St, Level 6, Singapore 0"),
        ("Tian", "1 Tian Road, Singapore 0", "1 Tian Road, Singapore 0"),
        # The name holds the only unit number, so it stays.
        ("Tian 02-83", "7 Rd, Tian 02-83, Singapore 0", "7 Rd, Tian 02-83, Singapore 0"),
        ("BLVD", "8 Rd, #1 BLVD, 018981", "8 Rd, #1, 018981"),
    ],
)
def test_the_address_does_not_repeat_the_name(
    data: Data, name: str, address: str, expected: str
) -> None:
    data.listings(row(title=name, address=address))
    assert data.publish()[0]["address"] == expected


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("1 Kadayanallur St, #01-10/11, Maxwell Food Centre, Singapore 069184", "#01-10/11"),
        ("18 Raffles Quay, Stall 5 & 6, Lau Pa Sat, Singapore 048582", "Stall 5 & 6"),
        ("Raffles Quay, Stall #25 18, Singapore 048582", "Stall #25"),
        ("1 Kadayanallur St, #01 26, Singapore 069184", "#01 26"),
        ("Kadayanallur St, #01-K1, Next to Maxwell MRT Exit 2", "#01-K1"),
        ("7 Wallich St, #B2 - 22 / 23 / 24, Singapore 078884", "#B2 - 22 / 23 / 24"),
        ("181 S Bridge Rd, #01-05 & #K1-04, Singapore 058743", "#01-05 & #K1-04"),
        ("1 Kadayanallur St, Unit No. 01-33, Singapore 069184", "01-33"),
        ("7 Wallich St, B2-33, Guoco Tower, Singapore 078884", "B2-33"),
        ("8 Club St, #01-06 Mercure, Singapore 069472", "#01-06"),
        # Not unit numbers
        ("42-44 Boat Quay, Singapore 049831", None),
        ("4-5 Lor Telok, Singapore 049018", None),
        ("27 Boon Tat St, #01, Singapore 069623", None),  # a floor
        ("24 Robinson Rd, Singapore 048545", None),
    ],
)
def test_reads_the_unit_number_from_the_address(
    data: Data, address: str, expected: str | None
) -> None:
    data.listings(row(title="Tian", address=address))
    assert data.publish()[0]["unit_number"] == expected
