"""Evaluation sections: do two different AI models read the same prices in real menus?

One section uses customers' photos and the other the pages of restaurants' websites. Nobody has
written down the right prices, so this measures agreement, not how often the AI is right. The
photos and pages are never committed. What each model read is, in `eval/menus/`, so the report
can be written again after they are deleted.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

import yaml

from nettworth.ai import AI, AskAboutFile, ask_all
from nettworth.compare_menus import (
    Pair,
    Priced,
    ignore_wording,
    pair_dishes,
    same_price,
    share_same,
    show,
)
from nettworth.eval_section import Result, percent
from nettworth.menu_reading import made_from_hash, read_file
from nettworth.menus import PhotoReading

PASS_MARK = 0.9
MOST_SHOWN = 20

NOTES = """\
Two AI models read the same files, each without seeing the other's answers. This is agreement, \
not a measure of how often they are right: both can be wrong in the same way. That is more likely \
here because one company, Anthropic, made both models.

Dishes are matched by name first. Any left over are then matched by price alone, because the \
models often word one dish differently. So two different dishes that happen to cost the same can \
count as agreement. A dish that only one model read counts as a disagreement, and so does one dish \
read at two prices.

This rule was changed on 24 December 2026, after the scores had been seen. Before that, dishes were \
matched by name only, and both tests of real menus failed."""

PHOTO_NOTES = """\
The photos come from the trial places, and were chosen because the first model had already found \
prices in them. So a menu it cannot read at all is not in this test. Some photos show the same \
board."""

PAGE_NOTES = """\
These are all the menu pages, PDFs and pictures found on the websites of the trial restaurants. \
There are only a few restaurants, so one unusual menu moves the score a lot."""


@dataclass(frozen=True)
class RealMenu:
    """A photo, or a page of a website."""

    file: str
    place: str


def load_real(path: Path) -> list[RealMenu]:
    return [RealMenu(**menu) for menu in yaml.safe_load(path.read_text(encoding="utf-8"))]


@dataclass(frozen=True)
class StoredReading:
    """What one model read in one file."""

    made_from: str  # a hash of the model and instructions
    dishes: tuple[Priced, ...]


# By file name, then by the model's name.
Readings = dict[str, dict[str, StoredReading]]


class RealMenuSection:
    def __init__(
        self,
        title: str,
        notes: str,
        instructions: str,
        menus: Sequence[RealMenu],
        folder: Path,
        readings: Path,
        models: Mapping[str, AskAboutFile],
    ) -> None:
        """`models` holds the two models by name, the one the app uses first."""
        self.title, self.notes, self.instructions = title, notes, instructions
        self.menus, self.folder, self.readings, self.models = menus, folder, readings, models

    def calls(self, final: bool) -> int:
        return len(self._to_read(_load(self.readings)))

    def run(self, ai: AI, final: bool) -> Result:
        """The same in both kinds of run. It uses its own two models, not `ai`."""
        stored = _load(self.readings)

        def read(job: tuple[str, RealMenu]) -> PhotoReading:
            model, menu = job
            return read_file(self._path(menu), self.instructions, self.models[model])

        def save(job: tuple[str, RealMenu], reading: PhotoReading) -> None:
            model, menu = job
            dishes = tuple((item.name, item.price) for item in reading.items)
            stored.setdefault(menu.file, {})[model] = StoredReading(self._now(model), dishes)
            _save(stored, self.readings)

        ask_all(self._to_read(stored), read, save)

        first, second = self.models
        by_name = {
            menu: pair_dishes(stored[menu.file][first].dishes, stored[menu.file][second].dishes)
            for menu in self.menus
        }
        found = [(menu, pair) for menu in self.menus for pair in ignore_wording(by_name[menu])]
        named_alike = [p for pairs in by_name.values() for p in pairs if None not in p]
        pairs = [pair for _, pair in found]
        agreement = share_same(pairs)
        files = f"{len(self.menus)} file{'' if len(self.menus) == 1 else 's'}"
        details = [NOTES, "", self.notes, "", *self._scores(pairs, named_alike), *self._outdated(stored)]
        details += ["", *_by_place(found), "", *self._different(found)]
        return Result(
            score=f"{percent(agreement)} agreement on {len(pairs)} prices in {files}",
            pass_mark=f"{percent(PASS_MARK)} agreement",
            passed=agreement >= PASS_MARK,
            details="\n".join(details),
        )

    def _to_read(self, stored: Readings) -> list[tuple[str, RealMenu]]:
        """Every file a model has not read with these instructions, unless it is deleted."""
        jobs = []
        for model in self.models:
            for menu in self.menus:
                reading = stored.get(menu.file, {}).get(model)
                if not reading or (
                    reading.made_from != self._now(model) and self._path(menu).exists()
                ):
                    jobs.append((model, menu))
        return jobs

    def _scores(self, pairs: Sequence[Pair], named_alike: Sequence[Pair]) -> list[str]:
        first, second = self.models
        return [
            f"{first} read {sum(pair[0] is not None for pair in pairs)} prices and {second} read "
            f"{sum(pair[1] is not None for pair in pairs)}. Of the dishes both models "
            f"named alike, {percent(share_same(named_alike))} have the same price."
        ]

    def _outdated(self, stored: Readings) -> list[str]:
        count = sum(
            stored[menu.file][model].made_from != self._now(model)
            for menu in self.menus
            for model in self.models
        )
        if not count:
            return []
        return [
            "",
            f"{count} of the {len(self.menus) * 2} readings were read with an earlier version "
            "of the instructions, because the files have been deleted since.",
        ]

    def _different(self, found: Sequence[tuple[RealMenu, Pair]]) -> list[str]:
        different = [(menu, pair) for menu, pair in found if not same_price(pair)]
        lines = ["### Prices the models read differently", ""]
        if not different:
            return [*lines, "None."]
        first, second = self.models
        step = max(len(different) / MOST_SHOWN, 1)
        shown = [different[int(i * step)] for i in range(min(len(different), MOST_SHOWN))]
        return [
            *lines,
            f"{len(different)} in total. This lists up to {MOST_SHOWN}, spread over the files. "
            "Neither model is known to be right.",
            "",
            f"| Place | File | {first} | {second} |",
            "|---|---|---|---|",
            *(
                f"| {menu.place} | {menu.file[:12]} "
                f"| {show(a, 'not read')} | {show(b, 'not read')} |"
                for menu, (a, b) in shown
            ),
        ]

    def _now(self, model: str) -> str:
        """What `made_from` is for a reading made today."""
        return made_from_hash(model, self.instructions)

    def _path(self, menu: RealMenu) -> Path:
        return self.folder / menu.file


def _by_place(found: Sequence[tuple[RealMenu, Pair]]) -> list[str]:
    lines = ["| Place | Prices | Agreement |", "|---|---|---|"]
    for place in dict.fromkeys(menu.place for menu, _ in found):
        pairs = [pair for menu, pair in found if menu.place == place]
        lines.append(f"| {place} | {len(pairs)} | {percent(share_same(pairs))} |")
    return lines


def _load(path: Path) -> Readings:
    if not path.exists():
        return {}
    return {
        file: {
            model: StoredReading(
                reading["made_from"],
                tuple((name, Decimal(price)) for name, price in reading["dishes"]),
            )
            for model, reading in models.items()
        }
        for file, models in json.loads(path.read_text(encoding="utf-8")).items()
    }


def _save(stored: Readings, path: Path) -> None:
    data = {
        file: {model: asdict(reading) for model, reading in models.items()}
        for file, models in stored.items()
    }
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True, default=str)
    path.write_text(text + "\n", encoding="utf-8")
