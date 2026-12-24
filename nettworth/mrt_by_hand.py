"""Ride times set by hand, where OneMap gives none that can be right.

They are in mrt_by_hand.yaml. The owner confirms or corrects each one with `make review`.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

HEAD = """\
# Ride times between neighbouring stations that OneMap gives no usable time for by itself, in
# seconds, and why each was chosen. The owner's answers are from `make review`, and win. `seen` is
# the time the owner was shown. This file is written again at every answer, so comments are lost.
"""


@dataclass(frozen=True)
class HandRide:
    ride: str  # such as "EW30-EW31"
    seconds: int
    why: str
    date: str  # when it was set
    answer: Mapping[str, Any] | None = None  # the owner's seconds, date, and the seconds they saw

    @property
    def used(self) -> int:
        return int(self.answer["seconds"]) if self.answer else self.seconds


def load_hand_rides(path: Path) -> list[HandRide]:
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return [HandRide(**{**one, "date": str(one["date"])}) for one in entries]


def seconds_by_hand(rides: Iterable[HandRide]) -> dict[str, int]:
    return {one.ride: one.used for one in rides}


def save_hand_rides(path: Path, rides: Sequence[HandRide]) -> None:
    entries = [
        {"ride": one.ride, "seconds": one.seconds, "why": one.why, "date": one.date}
        | ({"answer": dict(one.answer)} if one.answer else {})
        for one in rides
    ]
    text = yaml.safe_dump(entries, allow_unicode=True, sort_keys=False, width=100)
    staged = path.with_name(f"{path.name}.new")
    staged.write_text(HEAD + text, encoding="utf-8")
    staged.replace(path)  # in one step, so a crash cannot leave half a file
