"""Seam: the files agents read, as they are in the repository (spec story 12)."""

import json
import re
import sys
from collections.abc import Iterator
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
import yaml

from nettworth import public_schema
from nettworth.aircon import Aircon, AirconSource
from nettworth.cdc_vouchers import Answer
from nettworth.menus import Charges, DishType
from nettworth.overrides import BANDS
from nettworth.peak_times import MEALTIMES
from nettworth.place_type import PlaceType
from nettworth.public_fields import FIELDS, Visibility, schema_fields
from nettworth.public_schema import mistakes
from nettworth.review_topics import Category
from nettworth.spend import Source

ROOT = Path(__file__).parent.parent
PUBLIC = ROOT / "app" / "public"
GUIDE = (PUBLIC / "llms.txt").read_text(encoding="utf-8")
SCHEMA: dict[str, Any] = json.loads((PUBLIC / "data" / "schema.json").read_text(encoding="utf-8"))
DATA: dict[str, Any] = json.loads((PUBLIC / "data" / "places.json").read_text(encoding="utf-8"))
SITE = "https://nett-worth.pages.dev/"


def described(schema: dict[str, Any], path: str = "") -> Iterator[tuple[str, dict[str, Any]]]:
    """Every field and group in the schema, with what the schema says about it."""
    for name, inside in schema.get("properties", {}).items():
        yield f"{path}{name}", inside
        yield from described(inside, f"{path}{name}.")
    if "items" in schema:
        yield from described(schema["items"], path)


ENTRIES = {path.removeprefix("places."): inside for path, inside in described(SCHEMA)}


def test_the_schema_has_every_shown_field_and_no_other() -> None:
    shown = {name for name, visibility in FIELDS.items() if visibility is Visibility.SHOWN}
    assert {one.removeprefix("places.") for one in schema_fields(SCHEMA)} == shown


def test_no_field_is_described_where_the_checks_do_not_look() -> None:
    """They follow only "properties" and "items"."""
    assert not any("properties" in kind for kind in SCHEMA["$defs"].values())
    assert "patternProperties" not in json.dumps(SCHEMA)


def test_the_schema_describes_every_field_and_group() -> None:
    assert [name for name, inside in ENTRIES.items() if not inside.get("description")] == []


def test_every_field_must_be_there_and_no_other_can_be() -> None:
    """Otherwise a field left out of places.json would pass."""
    groups = [SCHEMA, SCHEMA["properties"]["places"]["items"], *ENTRIES.values()]
    groups += [inside["items"] for inside in ENTRIES.values() if "items" in inside]
    with_fields = [one for one in groups if "properties" in one]
    assert ENTRIES["menu.dishes"]["items"] in with_fields  # so lists inside lists are looked at too
    for one in with_fields:
        assert one["required"] == list(one["properties"])
        assert one["additionalProperties"] is False


def test_the_schema_says_what_every_null_means() -> None:
    def can_be_null(inside: dict[str, Any]) -> bool:
        reference = inside.get("$ref", "").rpartition("/")[2]
        kind = SCHEMA["$defs"].get(reference, inside)
        return "null" in kind.get("type", ()) or None in kind.get("enum", ())

    nullable = [name for name, inside in ENTRIES.items() if can_be_null(inside)]
    assert "reviews_plus.rating" in nullable and "menu.photo_posted" in nullable
    assert [name for name in nullable if "ull " not in ENTRIES[name]["description"]] == []


@pytest.mark.parametrize(
    ("field", "values"),
    [
        ("place_type", set(PlaceType)),
        ("categories", set(Category)),
        ("menu.dishes.type", set(DishType)),
        ("menu.charges", {*Charges, None}),
        ("spend.band", {*BANDS, None}),
        ("spend.source", {*Source, None}),
        ("aircon.answer", set(Aircon)),
        ("aircon.source", {*AirconSource, None}),
        ("cdc_vouchers.answer", set(Answer)),
        ("peak_times.queue_mealtimes", set(MEALTIMES)),
    ],
)
def test_the_schema_allows_the_values_the_code_can_give(field: str, values: set[Any]) -> None:
    kind = ENTRIES[field]
    assert set(kind.get("items", kind)["enum"]) == values


def test_the_published_data_matches_the_schema() -> None:
    assert list(mistakes(DATA, SCHEMA)) == []


@pytest.mark.parametrize(
    ("change", "where"),
    [
        ({"lat": "1.28"}, "places.0.lat"),
        ({"place_type": "Pub"}, "places.0.place_type"),
        ({"date_night": False}, "places.0.date_night"),  # it would say the place is unsuitable
        ({"basics_updated": "2026-02-30"}, "places.0.basics_updated"),
        ({"basics_updated": "28 December 2026"}, "places.0.basics_updated"),
        ({"hours": {"monday": []}}, "places.0.hours"),
        ({"hours": DATA["places"][0]["hours"] | {"monday": [["24:00", "02:00"]]}}, "places.0.hours.monday.0.0"),
        ({"surprise": 1}, "places.0"),
    ],
)
def test_data_that_does_not_match_stops_the_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: dict[str, Any], where: str
) -> None:
    data = deepcopy(DATA)
    data["places"][0] |= change
    (tmp_path / "places.json").write_text(json.dumps(data))
    (tmp_path / "schema.json").write_text(json.dumps(SCHEMA))
    monkeypatch.setattr(sys, "argv", ["public_schema", str(tmp_path)])
    with pytest.raises(SystemExit, match=rf"does not match schema.json:\n  {where}: "):
        public_schema.main()


def test_a_missing_field_does_not_match() -> None:
    data = deepcopy(DATA)
    del data["places"][0]["aircon"]
    [mistake] = mistakes(data, SCHEMA)
    assert "places.0: 'aircon' is a required property" in mistake


def test_the_build_runs_every_check() -> None:
    build = json.loads((ROOT / "app" / "package.json").read_text())["scripts"]["build"]
    assert "nettworth.public_fields app/dist &&" in build
    assert "nettworth.public_schema app/dist/data &&" in build
    assert "vitest run server/mcp.fields.test.ts &&" in build  # what the MCP connector's tools return


def test_the_guide_links_to_both_files_and_every_link_to_the_site_works() -> None:
    links = set(re.findall(rf"\({re.escape(SITE)}(.*?)\)", GUIDE))
    assert links >= {"data/places.json", "data/schema.json"}
    assert [link for link in links if link and not (PUBLIC / link).is_file()] == []
    assert f"{SITE}mcp" in GUIDE and (PUBLIC.parent / "functions/mcp.ts").is_file()  # the connector


def test_the_guide_only_names_fields_that_exist() -> None:
    names = {name.rpartition(".")[2] for name in ENTRIES}
    named = [one for one in re.findall(r"`([a-z_.]+)`", GUIDE) if one != "stations"]
    assert named and [one for one in named if one not in ENTRIES and one not in names] == []


def test_the_guide_gives_the_charge_rates_in_use() -> None:
    rates = yaml.safe_load((ROOT / "charges.yaml").read_text())
    service, gst = rates["service_charge_percent"], rates["gst_percent"]
    assert f"{service}% service charge and then {gst}% GST" in GUIDE


def test_the_guide_stops_saying_trial_places_after_the_first_full_run() -> None:
    assert len(DATA["places"]) <= 20 or "20 trial places" not in GUIDE, (
        "There are more than the 20 trial places now. Correct \"What it covers\" in llms.txt."
    )
