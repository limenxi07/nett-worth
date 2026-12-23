"""Seam 7: the raw folder. Review text and photos never stay longer than 7 days."""

import os
import time
from pathlib import Path

import pytest

from nettworth.raw import delete_all, delete_expired

DAY = 24 * 60 * 60


@pytest.fixture
def raw(tmp_path: Path) -> Path:
    """Holds a review file from 8 days ago and a photo from 6 days ago."""
    folder = tmp_path / "raw"
    for name, age_days in (("reviews/old.jsonl", 8), ("photos/recent.jpg", 6)):
        path = folder / name
        path.parent.mkdir(parents=True)
        path.write_text("private")
        written = time.time() - age_days * DAY
        os.utime(path, (written, written))
    return folder


def files(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.rglob("*") if path.is_file())


def test_files_older_than_7_days_are_deleted(raw: Path) -> None:
    assert delete_expired(raw) == 1
    assert files(raw) == ["recent.jpg"]


def test_everything_can_be_deleted_on_demand(raw: Path) -> None:
    assert delete_all(raw) == 2
    assert files(raw) == []


def test_a_missing_folder_is_fine(tmp_path: Path) -> None:
    assert delete_expired(tmp_path / "none") == 0
    assert delete_all(tmp_path / "none") == 0
