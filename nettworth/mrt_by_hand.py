"""Times that do not come from OneMap: rides it has no usable time for, and walks between trains.

The rides are in mrt_by_hand.yaml and the walks in mrt_transfers.yaml. A time with a reason (`why`)
is in doubt, so the owner confirms or corrects it with `make review`. Their answer wins.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class SetTime:
    between: tuple[str, str]  # two platform codes, or two lines that share a platform
    seconds: int
    back: int  # the other way
    why: str = ""  # why it needs checking, if it does
    date: str = ""  # when that was written
    answer: Mapping[str, Any] | None = None  # the owner's times, the date, and what they saw

    @property
    def used(self) -> tuple[int, int]:
        """The seconds there and back."""
        if self.answer:
            return self.answer["seconds"], self.answer["back"]
        return self.seconds, self.back

    def answered(self, seconds: int, back: int, today: str) -> "SetTime":
        seen = [self.seconds, self.back]
        answer = {"seconds": seconds, "back": back, "date": today, "data": self.date, "seen": seen}
        return replace(self, answer=answer)


def load_set_times(path: Path) -> list[SetTime]:
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return [
        SetTime(
            tuple(one["between"]), one["seconds"], one.get("back", one["seconds"]),
            one.get("why", ""), str(one.get("date", "")), one.get("answer"),
        )
        for one in entries
    ]  # fmt: skip


def save_set_times(path: Path, times: Iterable[SetTime]) -> None:
    """Keeps the comments at the top of the file, but no others."""
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = old.splitlines(keepends=True)
    head = lines[: next((i for i, line in enumerate(lines) if not line.startswith("#")), len(lines))]
    entries = [_entry(one) for one in times]
    text = yaml.safe_dump(
        entries, allow_unicode=True, default_flow_style=None, sort_keys=False, width=100
    )
    staged = path.with_name(f"{path.name}.new")
    staged.write_text("".join(head) + text, encoding="utf-8")
    staged.replace(path)  # in one step, so a crash cannot leave half a file


def _entry(one: SetTime) -> dict[str, Any]:
    entry: dict[str, Any] = {"between": list(one.between), "seconds": one.seconds}
    if one.back != one.seconds:
        entry["back"] = one.back
    if one.why:
        entry |= {"why": one.why, "date": one.date}
    if one.answer:
        entry["answer"] = dict(one.answer)
    return entry


def in_both_directions(times: Sequence[SetTime]) -> dict[tuple[str, str], int]:
    seconds = {}
    for one in times:
        a, b = one.between
        seconds[a, b], seconds[b, a] = one.used
    return seconds


def rides_by_hand(times: Sequence[SetTime]) -> dict[str, int]:
    """By the names rides have elsewhere, such as "EW30-EW31"."""
    return {f"{a}-{b}": seconds for (a, b), seconds in in_both_directions(times).items()}
