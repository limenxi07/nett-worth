"""Seam: a folder of files about to go public in, what must not be there out (spec 6.4 and 6.14)."""

import json
from pathlib import Path
from typing import Any

import pytest

from nettworth.public_fields import FIELDS, Visibility, problems

ROOT = Path(__file__).parent.parent
PLACE: dict[str, Any] = {
    "id": "id-1",
    "name": "Test Noodles",
    "cuisines": None,
    "categories": [],
    "hours": {"monday": [["09:00", "17:00"]], "tuesday": []},
}


def site(folder: Path, place: dict[str, Any], script: str = "") -> Path:
    (folder / "data").mkdir()
    (folder / "data" / "places.json").write_text(json.dumps({"places": [place]}))
    (folder / "app.js").write_text(script)
    return folder


def test_shown_fields_can_be_public(tmp_path: Path) -> None:
    assert problems(site(tmp_path, PLACE)) == []


@pytest.mark.parametrize(
    "extra",
    [
        {"exclusion_tallies": {"blank": 3}},
        {"exclusion_tallies": None},  # even with nothing in it
        {"spend": {"band": "$10–20", "exact_spend": 12.5}},
        {"menu": {"dishes": [{"name": "Laksa", "printed_price": 5}]}},
    ],
)
def test_an_internal_field_is_a_problem(tmp_path: Path, extra: dict[str, Any]) -> None:
    [problem] = problems(site(tmp_path, {**PLACE, **extra}))
    assert "Internal" in problem and "places.json" in problem


@pytest.mark.parametrize(
    "extra",
    [{"review_text": "Nice"}, {"hours": {"someday": []}}, {"hours": "A review"}],
)
def test_a_field_not_on_the_list_is_a_problem(tmp_path: Path, extra: dict[str, Any]) -> None:
    [problem] = problems(site(tmp_path, {**PLACE, **extra}))
    assert "not on the list" in problem


def test_a_field_beside_the_places_is_checked_too(tmp_path: Path) -> None:
    folder = site(tmp_path, PLACE)
    (folder / "extra.json").write_text(json.dumps({"reviewer": "Someone"}))
    [problem] = problems(folder)
    assert "reviewer" in problem


def test_only_the_travel_time_table_can_have_its_fields(tmp_path: Path) -> None:
    table = {"stations": [{"name": "Bedok", "lat": 1.3, "lon": 103.9}], "minutes": [[0]]}
    folder = site(tmp_path, PLACE)
    (folder / "data" / "stations.json").write_text(json.dumps(table))
    assert problems(folder) == []
    (folder / "data" / "stations.json").write_text(json.dumps({**table, "reviewer": "Someone"}))
    [problem] = problems(folder)
    assert "reviewer" in problem
    (folder / "data" / "stations.json").unlink()
    (folder / "data" / "other.json").write_text(json.dumps({"minutes": [[0]]}))
    [problem] = problems(folder)
    assert "minutes" in problem


def test_an_internal_field_inside_the_apps_code_is_a_problem(tmp_path: Path) -> None:
    [problem] = problems(site(tmp_path, PLACE, script='const a=[{"exact_spend":12.5}]'))
    assert "exact_spend" in problem and "app.js" in problem


def test_an_internal_field_inside_nested_lists_is_a_problem(tmp_path: Path) -> None:
    [problem] = problems(site(tmp_path, {**PLACE, "name": [[{"exact_spend": 1}]]}))
    assert "exact_spend" in problem


@pytest.mark.parametrize("name", ["reviews.csv", "photo.jpg", "places.geojson", "places.sqlite"])
def test_a_kind_of_file_that_cannot_be_checked_is_a_problem(tmp_path: Path, name: str) -> None:
    folder = site(tmp_path, PLACE)
    (folder / name).write_text("anything")
    [problem] = problems(folder)
    assert name in problem


@pytest.mark.parametrize("name", ["review_screen.html", "index.js"])
def test_the_review_screen_cannot_be_public(tmp_path: Path, name: str) -> None:
    folder = site(tmp_path, PLACE)
    (folder / name).write_text((ROOT / "nettworth" / "review_screen.html").read_text())
    [problem] = problems(folder)
    assert name in problem and "review screen" in problem


def test_what_the_review_screen_shows_cannot_be_public(tmp_path: Path) -> None:
    """Its photos are covered by the kinds of file above."""
    folder = site(tmp_path, PLACE)
    (folder / "state.json").write_text(json.dumps({"items": [{"kind": "charges"}], "entries": []}))
    assert any("not on the list" in problem for problem in problems(folder))


def test_an_empty_folder_is_a_problem(tmp_path: Path) -> None:
    """Otherwise a wrong path would pass without checking anything."""
    assert problems(tmp_path) != []


def test_every_internal_field_in_the_spec_is_marked_internal() -> None:
    internal = {name for name, visibility in FIELDS.items() if visibility is Visibility.INTERNAL}
    assert internal == {
        "date_night_reviews",
        "exclusion_tallies",
        "dish_mention_counts",
        "menu.dishes.printed_price",
        "menu.dishes.price_without_charges",
        "menu.promotions.printed_price",
        "menu.promotions.price_without_charges",
        "spend.exact_spend",
    }
