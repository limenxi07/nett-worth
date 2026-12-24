"""Seam: the list where the owner fills in cuisines that nothing else shows."""

import json
from pathlib import Path

import pytest

from nettworth.cuisine_review import CuisineReview

ALPHA, BETA = ("id-1", "Alpha: Cakes", "https://maps/1"), ("id-2", "日日茶", "https://maps/2")


def fill_in(file: Path, name: str, typed: str) -> None:
    """Type after "cuisines:" of this place, as the owner would."""
    before, after = file.read_text(encoding="utf-8").split(json.dumps(name, ensure_ascii=False))
    file.write_text(
        before
        + json.dumps(name, ensure_ascii=False)
        + after.replace("cuisines:", f"cuisines: {typed}", 1),
        encoding="utf-8",
    )


@pytest.fixture
def file(tmp_path: Path) -> Path:
    file = tmp_path / "review.yaml"
    CuisineReview(file).save([ALPHA, BETA])
    return file


def test_a_place_waits_until_it_is_filled_in(file: Path) -> None:
    assert CuisineReview(file).answers == {}
    assert "https://maps/1" in file.read_text()


@pytest.mark.parametrize(
    ("typed", "answer"),
    [
        ("French", ["French"]),
        ("French, Japanese", ["French", "Japanese"]),
        ("[French, Japanese]", ["French", "Japanese"]),
        ("none", []),
    ],
)
def test_reads_what_the_owner_typed(file: Path, typed: str, answer: list[str]) -> None:
    fill_in(file, "日日茶", typed)
    assert CuisineReview(file).answers == {"id-2": answer}


def test_an_answer_is_kept_and_a_place_no_longer_waiting_is_dropped(file: Path) -> None:
    fill_in(file, "日日茶", "French")
    CuisineReview(file).save([("id-3", "Gamma", "https://maps/3")])
    assert CuisineReview(file).answers == {"id-2": ["French"]}
    text = file.read_text()
    assert "Gamma" in text and "Alpha" not in text


def test_no_file_yet_means_no_answers(tmp_path: Path) -> None:
    assert CuisineReview(tmp_path / "none.yaml").answers == {}


@pytest.mark.parametrize("text", ["- place_id: [", "French", "- cuisines: French", "- place_id: 1"])
def test_a_broken_file_stops_with_its_name_and_is_not_overwritten(file: Path, text: str) -> None:
    file.write_text(text)
    with pytest.raises(SystemExit, match=r"review\.yaml"):
        CuisineReview(file)
    assert file.read_text() == text
