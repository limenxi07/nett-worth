"""The train times in doubt, for the review screen: what it shows, and saving the owner's answers.

The other items are about places. These are rides set by hand and walks between two trains, so an
answer is saved in mrt_by_hand.yaml or mrt_transfers.yaml, and the app's travel time table is worked
out again.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from nettworth.mrt_by_hand import SetTime, load_set_times, rides_by_hand, save_set_times
from nettworth.mrt_table import load_network, table
from nettworth.mrt_times import load_times
from nettworth.override_file import entry_id

RIDE, WALK = "ride time", "walk between trains"  # the kinds of item
LONGEST_SECONDS = 1800  # so that a slip of the keyboard is noticed


@dataclass(frozen=True)
class Doubt:
    """A time to check, and what it is about, in words."""

    kind: str
    file: Path
    time: SetTime
    title: str
    line: str
    links: list[tuple[str, str]]

    @property
    def key(self) -> str:
        return " - ".join(self.time.between)

    @property
    def answer_id(self) -> str:
        return entry_id({"key": self.key, **(self.time.answer or {})})


@dataclass(frozen=True)
class TrainReview:
    by_hand: Path
    transfers: Path
    network: Path
    times: Path
    output: Path

    def items(self) -> list[dict[str, Any]]:
        """In the same form as the page's other items."""
        return [_item(one) for one in self._doubts()]

    def entries(self) -> list[dict[str, Any]]:
        """The owner's answers, in the same form as the page's other answers."""
        return [
            {
                "id": one.answer_id,
                "place_id": "",
                "place": one.title,
                "date": str(one.time.answer["date"]),
                "says": [_seconds(*one.time.used)],
                "item": one.key,
            }
            for one in self._doubts()
            if one.time.answer
        ]

    def answer(self, key: str, answer: str, typed: str, today: date) -> None:
        [one] = [one for one in self._doubts() if one.key == key]
        seconds, back = one.time.seconds, one.time.back
        if answer != "right":
            if not re.fullmatch(r"\d{1,4}", typed) or not 0 < int(typed) <= LONGEST_SECONDS:
                raise ValueError(f"Type whole seconds, from 1 to {LONGEST_SECONDS}.")
            seconds = back = int(typed)
        self._save(one, one.time.answered(seconds, back, str(today)))

    def undo(self, entry: str) -> bool:
        """Whether there was such an answer."""
        for one in self._doubts():
            if one.time.answer and one.answer_id == entry:
                self._save(one, replace(one.time, answer=None))
                return True
        return False

    def _doubts(self) -> Iterator[Doubt]:
        network = load_network(self.network, self.transfers)
        rides = {
            (start.code, end.code): (line, start.name, end.name)
            for line, stops in network.lines.items()
            for a, b in zip(stops, stops[1:], strict=False)
            for start, end in ((a, b), (b, a))
        }
        for time in load_set_times(self.by_hand):
            if time.why and time.between in rides:
                line, start, end = rides[time.between]
                kind = "LRT" if "LRT" in line else "MRT"
                link = _maps("dir", origin=f"{start} {kind} Station, Singapore",
                             destination=f"{end} {kind} Station, Singapore", travelmode="transit")  # fmt: skip
                yield Doubt(RIDE, self.by_hand, time, f"{start} to {end}", line, [link])

        changes = {name: (here, there[0]) for here, there, name in reversed(network.transfers)}
        for time in load_set_times(self.transfers):
            if time.why and time.between in changes:
                (line, station), other = changes[time.between]
                lines = f"{line} to {other}"
                if time.between == (line, other):  # at every station they share
                    yield Doubt(WALK, self.transfers, time, lines, lines, [])
                else:
                    link = _maps("search", query=f"{station} MRT Station, Singapore")
                    yield Doubt(WALK, self.transfers, time, station, lines, [link])

    def _save(self, doubt: Doubt, new: SetTime) -> None:
        old = doubt.file.read_bytes()
        times = load_set_times(doubt.file)
        save_set_times(doubt.file, [new if one == doubt.time else one for one in times])
        try:
            network = load_network(self.network, self.transfers)
            by_hand = rides_by_hand(load_set_times(self.by_hand))
            staged = self.output.with_name(f"{self.output.name}.new")
            staged.write_text(table(network, load_times(self.times), by_hand))
            staged.replace(self.output)
        except BaseException:  # save both files or neither
            doubt.file.write_bytes(old)
            raise


def _item(doubt: Doubt) -> dict[str, Any]:
    time = doubt.time
    answer, state = time.answer, "waiting"
    if answer:
        state = "answered" if answer["seen"] == [time.seconds, time.back] else "changed"
    return {
        "key": doubt.key,
        "kind": doubt.kind,
        "state": state,
        "place_id": "",
        "place": doubt.title,
        "collected": time.date,
        "answered": answer and {
            "date": str(answer["date"]),
            "data": str(answer["data"]),
            "says": [_seconds(*time.used)],
        },
        "evidence": [
            {
                "title": "",
                "facts": [
                    ("Lines" if doubt.kind == WALK else "Line", doubt.line),
                    ("Our time", _seconds(time.seconds, time.back)),
                    ("Why", time.why),
                ],
                "links": doubt.links,
                "photos": [],
                "deleted": 0,
            }
        ],
    }  # fmt: skip


def _maps(page: str, **question: str) -> tuple[str, str]:
    return "Google Maps", f"https://www.google.com/maps/{page}/?{urlencode({'api': 1, **question})}"


def _seconds(there: int, back: int) -> str:
    words = f"{there} seconds"
    if there >= 60:
        words += f" ({there // 60} min {there % 60} s)"
    return words if there == back else f"{words}, and {back} back"
