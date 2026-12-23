"""The date night section of `make eval`, on invented reviews."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from nettworth.ai import AI
from nettworth.eval_date_night import DateNightSection, KnownPlace, load_places
from nettworth.eval_section import Result
from nettworth.evaluate import ROOT
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Review

BISTRO = KnownPlace("bistro", "Candle Bistro", "On romantic lists", True)
BURGERS = KnownPlace("burgers", "Burger Barn", "Fast food", False)


def collect(folder: Path, place: KnownPlace, *texts: str) -> None:
    reviews = [
        Review(f"{place.place_id}{n}", place.place_id, "2026-12-01", 4, text, "", None, ())
        for n, text in enumerate(texts)
    ]
    save_reviews(reviews, folder / "raw", place.place_id)


def run(folder: Path, *places: KnownPlace, final: bool = True) -> Result:
    def no_ai(instructions: str, sent: Any, schema: Mapping[str, Any]) -> Any:
        raise AssertionError("Date night needs no AI")

    tested = DateNightSection(places, folder / "raw", folder / "readings.json")
    assert tested.calls(final) == 0
    return tested.run(AI(no_ai, no_ai), final)


def test_scores_every_place_and_names_the_mistakes(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "So romantic", "Nice")
    collect(tmp_path, BURGERS, "Quick lunch")
    result = run(tmp_path, BISTRO, BURGERS)
    assert result.score == "50%: 1 of 2 places right"
    assert not result.passed
    assert "The tag went to 0 of 1 romantic places and 0 of 1 ordinary ones." in result.details
    assert "Wrong: Candle Bistro." in result.details


def test_all_right_is_a_pass(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "So romantic", "Lovely date night")
    collect(tmp_path, BURGERS, "Quick lunch")
    assert run(tmp_path, BISTRO, BURGERS).passed


def test_food_courts_are_judged_like_any_other_place(tmp_path: Path) -> None:
    hall = KnownPlace("hall", "Food Hall", "Food court", False)
    collect(tmp_path, hall, "Romantic", "Romantic")
    assert run(tmp_path, hall).score == "0%: 0 of 1 places right"


def test_compares_with_simpler_rules(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "Romantic", "Romantic")
    collect(tmp_path, BURGERS, "Our anniversary")
    details = run(tmp_path, BISTRO, BURGERS).details
    assert "| 2 reviews, as in the app | 100%: 2 of 2 right |" in details
    assert "| 1 review is enough | 50%: 1 of 2 right |" in details
    assert "| Never give the tag | 50%: 1 of 2 right |" in details


def test_a_tuning_run_leaves_the_test_places_alone(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "Romantic", "Romantic")
    assert run(tmp_path, BISTRO, final=False).score == "Not run"


def test_says_so_if_the_test_places_were_never_collected(tmp_path: Path) -> None:
    result = run(tmp_path, BISTRO)
    assert result.score == "Not tested" and not result.passed


def test_works_after_raw_files_are_deleted_and_stores_no_text(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "Romantic SECRETTEXT", "Date night")
    before = run(tmp_path, BISTRO)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    assert run(tmp_path, BISTRO) == before
    assert "SECRETTEXT" not in (tmp_path / "readings.json").read_text()


def test_the_committed_places_are_10_of_each_and_none_is_a_trial_place() -> None:
    places = load_places(ROOT / "eval" / "date_night" / "places.yaml")
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    assert len({place.place_id for place in places}) == 20
    assert sum(place.date_night for place in places) == 10
    assert not {place.place_id for place in places} & {place["place_id"] for place in trial}
