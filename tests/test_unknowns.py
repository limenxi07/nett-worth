"""The warnings that tell the owner which places show "Unknown" because a step was not run."""

import json
from pathlib import Path
from typing import Any

import pytest

from nettworth.unknowns import main

READ: dict[str, list[str] | None] = {"order_this": [], "maybe_skip": []}
UNREAD: dict[str, list[str] | None] = {"order_this": None, "maybe_skip": None}


def run(
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    no_menu: tuple[str, ...] = (),
    no_walks: tuple[str, ...] = (),
    no_aircon: tuple[str, ...] = (),
    no_vouchers: tuple[str, ...] = (),
    no_peaks: tuple[str, ...] = (),
    **places: dict[str, list[str] | None] | None,
) -> None:
    """`no_menu` names the places whose menus were never read, `no_walks` those with no stations,
    `no_aircon` those whose aircon was never decided, `no_vouchers` those not looked for on the
    official voucher list, and `no_peaks` those whose reviews were never read for queues."""
    file = folder / "places.json"
    rows: list[dict[str, Any]] = [
        {
            "name": name,
            "reviews_plus": found,
            "menu": None if name in no_menu else {"dishes": []},
            "nearest_stations": None if name in no_walks else [],
            "aircon": None if name in no_aircon else {"answer": "Unknown"},
            "cdc_vouchers": None if name in no_vouchers else {},
            "peak_times": None if name in no_peaks else {"busiest": []},
        }
        for name, found in places.items()
    ]
    file.write_text(json.dumps({"places": rows}))
    monkeypatch.setattr("sys.argv", ["unknowns", str(file)])
    main()


def test_names_each_place_and_the_command_that_fixes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run(
        tmp_path, monkeypatch, ("Gamma",), ("Beta",), ("Delta",), ("Delta",), ("Gamma",),
        Alpha=None, Beta=UNREAD, Gamma=READ, Delta=UNREAD,
    )  # fmt: skip
    assert capsys.readouterr().out.splitlines() == [
        "NEEDS ATTENTION: the app shows Unknown for",
        "  Reviews+ at 1 place: Alpha. "
        "Run `make refresh`, or for a trial place `make reviews` and `make ratings`, "
        "then `make places`.",
        "  Dishes at 2 places: Beta, Delta. "
        "Run `make refresh`, or for a trial place `make dishes`, then `make places`.",
        "  Menus at 1 place: Gamma. "
        "Run `make refresh`, or for a trial place `make menus`, then `make places`.",
        "  Nearest stations at 1 place: Beta. "
        "Run `make refresh`, or for a trial place `make walks`, then `make places`.",
        "  Aircon at 1 place: Delta. "
        "Run `make refresh`, or for a trial place `make labels`, then `make places`.",
        "  CDC vouchers at 1 place: Delta. Run `make vouchers`, then `make places`.",
        "  Peak times at 1 place: Gamma. "
        "Run `make refresh`, or for a trial place `make reviews` and `make labels`, "
        "then `make places`.",
    ]


def test_finding_no_dish_menu_or_aircon_is_not_flagged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, monkeypatch, Gamma=READ)
    assert capsys.readouterr().out == "No place shows Unknown because a step was not run.\n"
