"""The list of places whose cuisine nothing shows, for the owner to fill in by hand.

It is one YAML file. `make places` and `make refresh` add the places that are waiting. What the
owner fills in is used instead of what was found, and is kept from then on.
"""

import json
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

HEADER = """\
# Places whose cuisine could not be found. Fill in "cuisines:", then run `make places`.
#   cuisines: French              one cuisine
#   cuisines: French, Japanese    more than one. The app shows 3 at most
#   cuisines: none                it has no cuisine, so stop asking
# An answer replaces what the app finds by itself. To undo it, delete what you typed.
# `make places` and `make refresh` write this file again, so other changes to it are lost.
"""


class CuisineReview:
    """Read once, when made. Stops the program if the file is not as expected, so that a typing
    mistake cannot lose the owner's answers."""

    def __init__(self, file: Path) -> None:
        self._file = file
        self._answered: list[tuple[str, str, str]] = []  # ID, name and Google Maps link
        self.answers: dict[str, list[str]] = {}  # by ID. An empty list means "none"
        try:
            for entry in _entries(file):
                typed = _typed(entry["cuisines"])
                if typed is not None:
                    place = (entry["place_id"], entry["name"], entry["google_maps"])
                    self._answered.append(place)
                    self.answers[entry["place_id"]] = typed
        except (yaml.YAMLError, KeyError, TypeError) as error:
            sys.exit(f"{file.name} cannot be read. Correct it, then run this again.\n{error!r}")

    def save(self, waiting: Iterable[tuple[str, str, str]]) -> None:
        """Write the places still waiting (ID, name and link) first, then every answer."""
        lines = [HEADER]
        for place_id, name, link in [*waiting, *self._answered]:
            answer = self.answers.get(place_id)
            typed = "" if answer is None else f" {', '.join(answer) or 'none'}"
            lines.append(
                f"- name: {_quoted(name)}\n  cuisines:{typed}\n"
                f"  google_maps: {_quoted(link)}\n  place_id: {_quoted(place_id)}\n"
            )
        self._file.write_text("\n".join(lines), encoding="utf-8")


def _entries(file: Path) -> list[dict[str, Any]]:
    entries = yaml.safe_load(file.read_text(encoding="utf-8")) if file.exists() else None
    return entries or []


def _typed(cuisines: str | list[str] | None) -> list[str] | None:
    """What the owner typed, or None if nothing yet."""
    if cuisines is None:
        return None
    names = cuisines.split(",") if isinstance(cuisines, str) else cuisines
    return [name.strip() for name in names if name.strip().casefold() not in ("", "none")]


def _quoted(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)
