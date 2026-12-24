"""The ride times set by hand, for the review screen: what it shows, and saving the owner's answers.

The other items are about places. These are about the MRT, so an answer is saved in
mrt_by_hand.yaml, and the app's travel time table is worked out again.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from itertools import pairwise
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from nettworth.mrt_by_hand import HandRide, load_hand_rides, save_hand_rides
from nettworth.mrt_router import Stop, ride_name
from nettworth.mrt_table import load_network, table
from nettworth.mrt_times import load_times
from nettworth.override_file import entry_id

RIDE = "ride time"  # the kind of item
LONGEST_SECONDS = 1800  # so that a slip of the keyboard is noticed


@dataclass(frozen=True)
class RideReview:
    by_hand: Path
    network: Path
    times: Path
    output: Path

    def items(self) -> list[dict[str, Any]]:
        """In the same form as the page's other items."""
        where = self._where()
        return [_item(one, *where[one.ride]) for one in load_hand_rides(self.by_hand)]

    def entries(self) -> list[dict[str, Any]]:
        """The owner's answers, in the same form as the page's other answers."""
        where = self._where()
        return [
            {
                "id": _answer_id(one),
                "place_id": "",
                "place": _name(*where[one.ride][1:]),
                "date": str(one.answer["date"]),
                "says": _says(one),
                "item": one.ride,
            }
            for one in load_hand_rides(self.by_hand)
            if one.answer
        ]

    def answer(self, ride: str, answer: str, typed: str, today: date) -> None:
        rides = load_hand_rides(self.by_hand)
        [one] = [one for one in rides if one.ride == ride]
        if answer == "right":
            seconds = one.seconds
        elif re.fullmatch(r"\d{1,4}", typed) and 0 < int(typed) <= LONGEST_SECONDS:
            seconds = int(typed)
        else:
            raise ValueError(f"Type whole seconds, from 1 to {LONGEST_SECONDS}.")
        new = {"seconds": seconds, "date": str(today), "data": one.date, "seen": one.seconds}
        self._save([replace(one, answer=new) if one.ride == ride else one for one in rides])

    def undo(self, entry: str) -> bool:
        """Whether there was such an answer."""
        rides = load_hand_rides(self.by_hand)
        left = [replace(one, answer=None) if _answer_id(one) == entry else one for one in rides]
        if left == rides:
            return False
        self._save(left)
        return True

    def _save(self, rides: Sequence[HandRide]) -> None:
        by_hand = {one.ride: one.used for one in rides}
        text = table(load_network(self.network), load_times(self.times), by_hand)
        save_hand_rides(self.by_hand, rides)
        self.output.write_text(text)

    def _where(self) -> dict[str, tuple[str, Stop, Stop]]:
        """The line and stations of each ride."""
        lines = load_network(self.network).lines
        return {
            ride_name(a, b): (line, a, b) for line, stops in lines.items() for a, b in pairwise(stops)
        }


def _item(ride: HandRide, line: str, start: Stop, end: Stop) -> dict[str, Any]:
    state = "waiting"
    if ride.answer:
        state = "answered" if ride.answer["seen"] == ride.seconds else "changed"
    kind = "LRT" if "LRT" in line else "MRT"
    directions = urlencode(
        {
            "api": 1,
            "origin": f"{start.name} {kind} Station, Singapore",
            "destination": f"{end.name} {kind} Station, Singapore",
            "travelmode": "transit",
        }
    )
    time = f"{ride.seconds // 60} min {ride.seconds % 60} s ({ride.seconds} seconds)"
    facts = [("Line", line), ("Time worked out", time), ("Why", ride.why)]
    return {
        "key": ride.ride,
        "kind": RIDE,
        "state": state,
        "place_id": "",
        "place": _name(start, end),
        "collected": ride.date,
        "answered": ride.answer and {
            "date": str(ride.answer["date"]),
            "data": str(ride.answer["data"]),
            "says": _says(ride),
        },
        "evidence": [
            {
                "title": "",
                "facts": facts,
                "links": [("Google Maps", f"https://www.google.com/maps/dir/?{directions}")],
                "photos": [],
                "deleted": 0,
            }
        ],
    }  # fmt: skip


def _name(start: Stop, end: Stop) -> str:
    return f"{start.name} to {end.name}"


def _says(ride: HandRide) -> list[str]:
    return [f"{ride.used} seconds"]


def _answer_id(ride: HandRide) -> str:
    return entry_id({"ride": ride.ride, **(ride.answer or {})})
