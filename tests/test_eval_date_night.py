"""The date night section of `make eval`, with the AI replaced by scores given for each photo ID."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from nettworth.ai import AI
from nettworth.eval_date_night import DateNightSection, KnownPlace, load_places, says_romantic
from nettworth.eval_section import Result
from nettworth.evaluate import ROOT
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Photo, Review

BISTRO = KnownPlace("bistro", "Candle Bistro", "On romantic lists", True)
BURGERS = KnownPlace("burgers", "Burger Barn", "Fast food", False)


class FakeAI:
    """A photo's name ends in the score it gets for every quality, or in 0 if it shows food."""

    def __init__(self) -> None:
        self.sent: list[str] = []

    def ask(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        raise AssertionError("Date night is judged from photos only")

    def ask_about_file(self, instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        self.sent.append(file.stem)
        score = int(file.stem[-1])
        qualities = ("lighting", "decor", "comfort", "tidiness")
        return {"shows_place": score > 0, **dict.fromkeys(qualities, score or 1)}


def collect(folder: Path, place: KnownPlace, scores: str, *texts: str) -> None:
    """Give the place these reviews. The first has one photo for each digit in `scores`."""
    photos = tuple(Photo(f"{place.place_id}{n}-{s}", None, "") for n, s in enumerate(scores))
    reviews = [
        Review(f"{place.place_id}{n}", place.place_id, "2026-12-01", 4, text, "", None,
               photos if n == 0 else ())
        for n, text in enumerate(texts or ("Nice",))
    ]  # fmt: skip
    save_reviews(reviews, folder / "raw", place.place_id)
    (folder / "raw" / "photos").mkdir(exist_ok=True)
    for photo in photos:
        (folder / "raw" / "photos" / f"{photo.photo_id}.jpg").write_bytes(b"photo")


def section(folder: Path, ai: FakeAI, *places: KnownPlace) -> DateNightSection:
    return DateNightSection(
        places, folder / "raw", folder / "readings.json", "small", ai.ask_about_file
    )


def run(tested: DateNightSection, ai: FakeAI, final: bool = True) -> Result:
    return tested.run(AI(ai.ask, ai.ask_about_file), final)


def test_scores_only_assessed_places_and_counts_the_rest(tmp_path: Path) -> None:
    unseen = KnownPlace("unseen", "Unseen", "On romantic lists", True)
    collect(tmp_path, BISTRO, "4440")
    collect(tmp_path, BURGERS, "222")
    collect(tmp_path, unseen, "5500")
    ai = FakeAI()
    result = run(section(tmp_path, ai, BISTRO, BURGERS, unseen), ai)
    assert result.score == "100%: 2 of 2 assessed places right, 1 not assessed"
    assert result.passed


def test_food_courts_are_scored_like_any_other_place(tmp_path: Path) -> None:
    hall = KnownPlace("hall", "Food Hall", "Food court", False)
    collect(tmp_path, hall, "555")
    ai = FakeAI()
    result = run(section(tmp_path, ai, hall), ai)
    assert result.score == "0%: 0 of 1 assessed places right, 0 not assessed"
    assert not result.passed


def test_none_assessed_is_not_a_pass(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "55")
    ai = FakeAI()
    assert not run(section(tmp_path, ai, BISTRO), ai).passed


def test_compares_with_a_baseline_that_reads_reviews(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "444", "Perfect for our anniversary")
    collect(tmp_path, BURGERS, "555", "Cheap")
    ai = FakeAI()
    result = run(section(tmp_path, ai, BISTRO, BURGERS), ai)
    assert result.score.startswith("50%")
    assert "| Baseline, words in reviews | 100%: 2 of 2 right, 0 not assessed |" in result.details


def test_reports_each_kind_of_place_apart_and_names_the_mistakes(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "333")
    collect(tmp_path, BURGERS, "222")
    ai = FakeAI()
    details = run(section(tmp_path, ai, BISTRO, BURGERS), ai).details
    assert "The tag went to 0 of 1 romantic places and 0 of 1 ordinary ones." in details
    assert "Wrong: Candle Bistro." in details


def test_two_reviews_give_the_tag_and_photos_alone_are_reported_too(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "0", "So romantic", "Lovely date night")
    ai = FakeAI()
    result = run(section(tmp_path, ai, BISTRO), ai)
    assert result.score == "100%: 1 of 1 assessed places right, 0 not assessed"
    assert "| Photos alone | none assessed |" in result.details


def test_says_which_model_read_the_photos_even_after_a_newer_one_comes_out(
    tmp_path: Path,
) -> None:
    collect(tmp_path, BISTRO, "444")
    ai = FakeAI()
    run(section(tmp_path, ai, BISTRO), ai)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    newer = DateNightSection(
        [BISTRO], tmp_path / "raw", tmp_path / "readings.json", "newer", ai.ask_about_file
    )
    assert "Photos were read by small." in run(newer, ai).details


def test_the_committed_report_leaves_out_scores_which_are_internal(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "554")  # averages 4.67
    ai = FakeAI()
    assert "4.67" not in run(section(tmp_path, ai, BISTRO), ai).details


def test_the_ai_sees_photos_only_and_not_which_place_it_is(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "444")
    ai = FakeAI()
    run(section(tmp_path, ai, BISTRO), ai)
    assert sorted(ai.sent) == ["bistro0-4", "bistro1-4", "bistro2-4"]


def test_a_tuning_run_leaves_the_test_places_alone(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "444")
    ai = FakeAI()
    tested = section(tmp_path, ai, BISTRO)
    result = run(tested, ai, final=False)
    assert (tested.calls(False), ai.sent, result.score) == (0, [], "Not run")


def test_says_so_if_the_test_places_were_never_collected(tmp_path: Path) -> None:
    ai = FakeAI()
    result = run(section(tmp_path, ai, BISTRO), ai)
    assert result.score == "Not tested" and not result.passed


def test_works_after_raw_files_are_deleted_and_stores_no_text(tmp_path: Path) -> None:
    collect(tmp_path, BISTRO, "444", "Romantic SECRETTEXT")
    ai = FakeAI()
    tested = section(tmp_path, ai, BISTRO)
    assert tested.calls(True) == 3
    before = run(tested, ai)
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    assert tested.calls(True) == 0
    assert run(tested, ai) == before
    assert len(ai.sent) == 3
    assert "SECRETTEXT" not in (tmp_path / "readings.json").read_text()


@pytest.mark.parametrize(
    ("text", "expected"),
    [("So ROMANTIC!", True), ("Good for date night", True), ("Quick lunch", False)],
)
def test_baseline_looks_for_words(text: str, expected: bool) -> None:
    assert says_romantic(text) is expected


def test_the_committed_places_are_10_of_each_and_none_is_a_trial_place() -> None:
    places = load_places(ROOT / "eval" / "date_night" / "places.yaml")
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    assert len({place.place_id for place in places}) == 20
    assert sum(place.date_night for place in places) == 10
    assert not {place.place_id for place in places} & {place["place_id"] for place in trial}
