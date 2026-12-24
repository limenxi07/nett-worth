"""What `make refresh` has finished so far, so that a stopped run carries on without paying again.

A run keeps its raw reviews and photos in one folder, apart from the trial's. The folder is deleted
once the run succeeds. If it never does, the next command that runs this file deletes it after 7
days (spec 6.4). Labels already made stay in SQLite.
"""

import json
import shutil
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

from nettworth.raw import RAW

FOLDER = RAW / "refresh"
KEPT_FOR = timedelta(days=7)


@dataclass
class Batch:
    """Places whose reviews are fetched in one paid Apify run."""

    places: list[str]
    per_place: int
    since: str | None  # only reviews posted from this date, or None for the newest ones
    run_id: str | None = None  # Apify's, once it has been started
    saved: bool = False
    expected: dict[str, int] = field(default_factory=dict)  # about how many reviews each has
    failed: list[str] = field(default_factory=list)  # places that gave none, but should have


@dataclass
class Run:
    started: str
    places: dict[str, str | None]  # ID to hawker centre, if any. Fixed when the run starts
    batches: list[Batch] | None = None  # None until the cost is agreed to be within the limits


def load_run(folder: Path, today: date) -> Run | None:
    """The run to carry on with, or None to start a new one. Deletes a run that is too old."""
    delete_if_old(folder, today)
    file = folder / "run.json"
    if not file.exists():
        return None
    data = json.loads(file.read_text(encoding="utf-8"))
    batches = data["batches"]
    return Run(
        data["started"],
        data["places"],
        None if batches is None else [Batch(**batch) for batch in batches],
    )


def save_run(folder: Path, run: Run) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    new = folder / "run.json.new"
    new.write_text(json.dumps(asdict(run), indent=1), encoding="utf-8")
    new.replace(folder / "run.json")  # in one step, so a crash cannot leave half a file


def delete_run(folder: Path) -> None:
    shutil.rmtree(folder, ignore_errors=True)


def delete_if_old(folder: Path, today: date) -> bool:
    """Delete the run if it started 7 days ago or more. One with no date cannot carry on either."""
    if not folder.exists():
        return False
    file = folder / "run.json"
    if file.exists():
        started = date.fromisoformat(json.loads(file.read_text(encoding="utf-8"))["started"])
        if today - started < KEPT_FOR:
            return False
    delete_run(folder)
    return True


if __name__ == "__main__":
    if delete_if_old(FOLDER, date.today()):
        print("Deleted the reviews and photos of a refresh that did not finish within 7 days.")
