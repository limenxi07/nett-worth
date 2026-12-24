"""The warnings that tell the owner which places show "Unknown" because a step was not run."""

import json
from pathlib import Path

import pytest

from nettworth.unknowns import main

READ: dict[str, list[str] | None] = {"order_this": [], "maybe_skip": []}
UNREAD: dict[str, list[str] | None] = {"order_this": None, "maybe_skip": None}


def run(
    folder: Path, monkeypatch: pytest.MonkeyPatch, **places: dict[str, list[str] | None] | None
) -> None:
    file = folder / "places.json"
    rows = [{"name": name, "reviews_plus": found} for name, found in places.items()]
    file.write_text(json.dumps({"places": rows}))
    monkeypatch.setattr("sys.argv", ["unknowns", str(file)])
    main()


def test_names_each_place_and_the_command_that_fixes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, monkeypatch, Alpha=None, Beta=UNREAD, Gamma=READ, Delta=UNREAD)
    assert capsys.readouterr().out.splitlines() == [
        "NEEDS ATTENTION: the app shows Unknown for",
        "  Reviews+ at 1 place: Alpha. Run `make reviews` and `make ratings`, then `make places`.",
        "  Dishes at 2 places: Beta, Delta. Run `make dishes`, then `make places`.",
    ]


def test_finding_no_dish_is_not_flagged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, monkeypatch, Gamma=READ)
    assert capsys.readouterr().out == "No place shows Unknown for Reviews+ or dishes.\n"
