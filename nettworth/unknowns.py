"""Tells the owner which places show "Unknown" because a step was not run.

`make places` prints this, and `make build` and `make deploy` print it again before anything goes
online. It is only a warning. Unknown cuisines, hours and spend are not here: running a step
again would not find them.
"""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any


def main() -> None:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("\n".join(unknowns(data["places"])))


def unknowns(places: Sequence[dict[str, Any]]) -> list[str]:
    """The lines to print about these places, as they are in the app's data file."""
    unrated = [one["name"] for one in places if not one["reviews_plus"]]
    rated = [one for one in places if one["reviews_plus"]]
    unread = [one["name"] for one in rated if one["reviews_plus"]["order_this"] is None]
    no_menu = [one["name"] for one in places if one["menu"] is None]
    no_walks = [one["name"] for one in places if one["nearest_stations"] is None]
    no_aircon = [one["name"] for one in places if one["aircon"] is None]
    no_vouchers = [one["name"] for one in places if one["cdc_vouchers"] is None]
    no_peaks = [one["name"] for one in places if one["peak_times"] is None]
    lines = []
    if unrated:
        lines.append(f"  Reviews+ at {_list(unrated)}. {_fix('make reviews` and `make ratings')}")
    if unread:
        lines.append(f"  Dishes at {_list(unread)}. {_fix('make dishes')}")
    if no_menu:
        lines.append(f"  Menus at {_list(no_menu)}. {_fix('make menus')}")
    if no_walks:
        lines.append(f"  Nearest stations at {_list(no_walks)}. {_fix('make walks')}")
    if no_aircon:
        lines.append(f"  Aircon at {_list(no_aircon)}. {_fix('make labels')}")
    if no_vouchers:
        fix = "Run `make vouchers`, then `make places`."
        lines.append(f"  CDC vouchers at {_list(no_vouchers)}. {fix}")
    if no_peaks:
        lines.append(f"  Peak times at {_list(no_peaks)}. {_fix('make reviews` and `make labels')}")
    if not lines:
        return ["No place shows Unknown because a step was not run."]
    return ["NEEDS ATTENTION: the app shows Unknown for", *lines]


def _fix(command: str) -> str:
    """The commands for one step cover only the trial places."""
    return f"Run `make refresh`, or for a trial place `{command}`, then `make places`."


def _list(names: list[str]) -> str:
    return f"{len(names)} place{'' if len(names) == 1 else 's'}: {', '.join(names)}"


if __name__ == "__main__":
    main()
