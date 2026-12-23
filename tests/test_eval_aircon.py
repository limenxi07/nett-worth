"""The aircon section of `make eval`, with the AI replaced by simple rules."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from nettworth.ai import AI
from nettworth.aircon import Aircon
from nettworth.areas import load_areas
from nettworth.eval_aircon import AirconSection, KnownPlace, baseline, load_places
from nettworth.evaluate import ROOT
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Photo, Review

STALL = KnownPlace("stall", "Porridge", "Hawker Centre", Aircon.NO)
MALL = KnownPlace("mall", "Sushi", "Mall basement", Aircon.YES)


class FakeAI:
    """Reads "cold" as Yes and "fans" as No, in review text and photo names."""

    def __init__(self) -> None:
        self.sent: list[str] = []

    def ask(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        self.sent.append(text)
        nothing = {"vouchers": "Unknown", "queues": [], "cuisines": [], "categories": []}
        return {
            "reviews": [
                {"number": r["number"], "aircon": _judge(r["text"]), **nothing}
                for r in json.loads(text)
            ]
        }

    def ask_about_file(self, instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        self.sent.append(file.stem)
        return {"aircon": _judge(file.stem)}


def _judge(text: str) -> str:
    return "Yes" if "cold" in text else "No" if "fans" in text else "Unknown"


def collect(folder: Path, place: KnownPlace, texts: list[str], photos: list[str]) -> None:
    found = tuple(Photo(photo, None, "") for photo in photos)
    reviews = [
        Review(f"{place.place_id}{n}", place.place_id, "2026-12-01", 4, text, "", None,
               found if n == 0 else ())
        for n, text in enumerate(texts)
    ]  # fmt: skip
    save_reviews(reviews, folder / "raw", place.place_id)
    (folder / "raw" / "photos").mkdir(exist_ok=True)
    for photo in photos:
        (folder / "raw" / "photos" / f"{photo}.jpg").write_bytes(b"photo")


def section(folder: Path, ai: FakeAI, *places: KnownPlace) -> AirconSection:
    connected = AI(ai.ask, ai.ask_about_file)
    return AirconSection(places, folder / "raw", folder / "readings.json", "small", connected)


def test_scores_only_answers_other_than_unknown_and_counts_the_unknowns(tmp_path: Path) -> None:
    quiet = KnownPlace("quiet", "Quiet", "Mall", Aircon.YES)
    collect(tmp_path, STALL, ["only fans"], ["fans1"])
    collect(tmp_path, MALL, ["so cold"], ["cold1"])
    collect(tmp_path, quiet, ["tasty"], ["food"])
    ai = FakeAI()
    result = section(tmp_path, ai, STALL, MALL, quiet).run(AI(ai.ask, ai.ask_about_file), True)
    assert result.score == "100%: 2 of 2 answers right, 1 Unknown"
    assert result.passed


def test_a_wrong_answer_can_fail_it(tmp_path: Path) -> None:
    collect(tmp_path, STALL, ["so cold", "cold"], [])
    ai = FakeAI()
    result = section(tmp_path, ai, STALL).run(AI(ai.ask, ai.ask_about_file), True)
    assert result.score == "0%: 0 of 1 answers right, 0 Unknown"
    assert not result.passed


def test_all_unknown_is_not_a_pass(tmp_path: Path) -> None:
    collect(tmp_path, STALL, ["tasty"], [])
    ai = FakeAI()
    assert not section(tmp_path, ai, STALL).run(AI(ai.ask, ai.ask_about_file), True).passed


def test_the_ai_is_not_told_which_place_it_is(tmp_path: Path) -> None:
    collect(tmp_path, STALL, ["only fans"], ["fans1"])
    ai = FakeAI()
    section(tmp_path, ai, STALL).run(AI(ai.ask, ai.ask_about_file), True)
    assert ai.sent and not any("Porridge" in s or "Hawker" in s for s in ai.sent)


def test_a_tuning_run_leaves_the_test_places_alone(tmp_path: Path) -> None:
    collect(tmp_path, STALL, ["only fans"], ["fans1"])
    ai = FakeAI()
    tested = section(tmp_path, ai, STALL)
    result = tested.run(AI(ai.ask, ai.ask_about_file), False)
    assert (tested.calls(False), ai.sent, result.score) == (0, [], "Not run")


def test_says_so_if_the_test_places_were_never_collected(tmp_path: Path) -> None:
    ai = FakeAI()
    result = section(tmp_path, ai, STALL).run(AI(ai.ask, ai.ask_about_file), True)
    assert result.score == "Not tested" and not result.passed


def test_works_after_raw_files_are_deleted_and_stores_no_text(tmp_path: Path) -> None:
    collect(tmp_path, STALL, ["only fans SECRETTEXT"], ["fans1"])
    ai = FakeAI()
    tested = section(tmp_path, ai, STALL)
    assert tested.calls(True) == 2
    before = tested.run(AI(ai.ask, ai.ask_about_file), True)
    assert len(ai.sent) == 2
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    assert tested.calls(True) == 0
    assert tested.run(AI(ai.ask, ai.ask_about_file), True) == before
    assert "SECRETTEXT" not in (tmp_path / "readings.json").read_text()


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("Aircon is great", Aircon.YES),
        ("There is no aircon here", Aircon.NO),
        ("Tasty", Aircon.UNKNOWN),
    ],
)
def test_baseline_looks_for_words(text: str, answer: Aircon) -> None:
    assert baseline(text) is answer


def test_the_committed_places_are_10_of_each_and_none_is_a_trial_place() -> None:
    places = load_places(ROOT / "eval" / "aircon" / "places.yaml")
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    assert len({place.place_id for place in places}) == 20
    assert sum(place.aircon is Aircon.YES for place in places) == 10
    assert sum(place.aircon is Aircon.NO for place in places) == 10
    assert not {place.place_id for place in places} & {place["place_id"] for place in trial}


def test_every_hawker_centre_has_an_aircon_value() -> None:
    centres = load_areas(ROOT / "areas.yaml").hawker_centres
    assert [centre.aircon for centre in centres] == [Aircon.NO, Aircon.NO, Aircon.UNKNOWN]
