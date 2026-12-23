"""Seam 7: the raw folder. Nothing is deleted until the owner says yes."""

from pathlib import Path

import pytest

from nettworth.raw import delete_after_asking


@pytest.fixture
def raw(tmp_path: Path) -> Path:
    for name in ("reviews/a.jsonl", "photos/a.jpg", "photos/b.jpg"):
        path = tmp_path / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * 1_000_000)
    return tmp_path / "raw"


def files(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.rglob("*") if path.is_file())


def test_says_what_will_go_and_deletes_after_a_yes(raw: Path) -> None:
    questions: list[str] = []

    def say_yes(question: str) -> str:
        questions.append(question)
        return "yes"

    assert delete_after_asking(raw, say_yes) == 3
    assert files(raw) == []
    assert "3 raw files (3 MB)" in questions[0]


@pytest.mark.parametrize("answer", ["", "n", "no", "y", "maybe"])
def test_anything_but_yes_deletes_nothing(raw: Path, answer: str) -> None:
    assert delete_after_asking(raw, lambda question: answer) == 0
    assert files(raw) == ["a.jpg", "a.jsonl", "b.jpg"]


def test_does_not_ask_when_there_is_nothing_to_delete(tmp_path: Path) -> None:
    def fail(question: str) -> str:
        raise AssertionError("should not ask")

    assert delete_after_asking(tmp_path / "none", fail) == 0
