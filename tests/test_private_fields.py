"""Seam: the repository's files in, what must not be there out (spec 8.2)."""

from pathlib import Path

import pytest

from nettworth.private_fields import private_data


def check(folder: Path, name: str, content: str = "") -> list[str]:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return private_data(folder, [name])


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("eval/a.json", '{"places": [{"reviewText": "Nice"}]}'),
        ("eval/a.json", '[[{"reviewer_name": "Someone"}]]'),
        ("eval/a.yaml", "- photos: [a]"),
        ("eval/photo.jpg", ""),
        ("data/copy.sqlite", ""),
        ("reviews.jsonl", ""),
    ],
)
def test_private_data_is_found(tmp_path: Path, name: str, content: str) -> None:
    [problem] = check(tmp_path, name, content)
    assert name in problem


def test_derived_data_code_and_drawn_menus_are_fine(tmp_path: Path) -> None:
    assert check(tmp_path, "places.json", '{"places": [{"menu": {"photo_posted": "2026"}}]}') == []
    assert check(tmp_path, "nettworth/reviews.py", "text = 1") == []
    assert check(tmp_path, "eval/menus/generated/001.jpg") == []


def test_a_file_already_deleted_is_ignored(tmp_path: Path) -> None:
    assert private_data(tmp_path, ["gone.json"]) == []
