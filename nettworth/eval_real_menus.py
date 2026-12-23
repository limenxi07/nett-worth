"""Evaluation section: do two different AI models read the same prices in real menu photos?

Nobody has written down the right prices for these photos, so this measures agreement, not how
often the AI is right. The photos are never committed. What each model read is kept in
`eval/menus/real_readings.json`, so the report can be written again after they are deleted.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

from nettworth.ai import AI, AskAboutFile, ask_all
from nettworth.compare_menus import Priced, pair_dishes, same_price, share_same
from nettworth.eval_menus import show
from nettworth.eval_section import Result, percent
from nettworth.menu_reading import PHOTO_INSTRUCTIONS, made_from_hash, read_file
from nettworth.menus import PhotoReading

PASS_MARK = 0.9
MOST_SHOWN = 20

NOTES = """\
Two AI models read the same real photos, each without seeing the other's answers. This is \
agreement, not a measure of how often they are right: both can be wrong in the same way. That is \
more likely here because one company, Anthropic, made both models.

A dish that only one model read counts as a disagreement. The photos come from the trial places, \
and were chosen because the first model had already found prices in them. So a menu it cannot read \
at all is not in this test. Some photos show the same board."""


@dataclass(frozen=True)
class RealPhoto:
    photo_id: str
    place: str


def load_photos(path: Path) -> list[RealPhoto]:
    return [RealPhoto(**photo) for photo in yaml.safe_load(path.read_text(encoding="utf-8"))]


class RealMenuSection:
    title = "Reading real menus"

    def __init__(
        self,
        photos: Sequence[RealPhoto],
        folder: Path,
        readings: Path,
        models: Mapping[str, AskAboutFile],
    ) -> None:
        """`models` holds the two models by name, the one the app uses first."""
        self.photos, self.folder, self.readings, self.models = photos, folder, readings, models

    def calls(self, final: bool) -> int:
        return len(self._to_read(self._stored()))

    def run(self, ai: AI, final: bool) -> Result:
        """The same in both kinds of run. It uses its own two models, not `ai`."""
        stored = self._stored()

        def save(job: tuple[str, RealPhoto], reading: PhotoReading) -> None:
            model, photo = job
            stored.setdefault(photo.photo_id, {})[model] = {
                "made_from": made_from_hash(model, PHOTO_INSTRUCTIONS),
                "dishes": [[item.name, str(item.price)] for item in reading.items],
            }
            text = json.dumps(stored, ensure_ascii=False, indent=1, sort_keys=True)
            self.readings.write_text(text + "\n", encoding="utf-8")

        def read(job: tuple[str, RealPhoto]) -> PhotoReading:
            model, photo = job
            return read_file(self._file(photo), PHOTO_INSTRUCTIONS, self.models[model])

        ask_all(self._to_read(stored), read, save)
        return self._result(stored)

    def _result(self, stored: Mapping[str, Any]) -> Result:
        first, second = self.models
        found = [
            (photo, pair)
            for photo in self.photos
            for pair in pair_dishes(
                _dishes(stored[photo.photo_id][first]), _dishes(stored[photo.photo_id][second])
            )
        ]
        pairs = [pair for _, pair in found]
        in_both = [pair for pair in pairs if None not in pair]
        different = [(photo, pair) for photo, pair in found if not same_price(pair)]
        agreement = share_same(pairs)
        old = sum(
            stored[photo.photo_id][model]["made_from"] != made_from_hash(model, PHOTO_INSTRUCTIONS)
            for photo in self.photos
            for model in self.models
        )
        lines = [
            NOTES,
            "",
            f"{first} read {sum(pair[0] is not None for pair in pairs)} prices and {second} read "
            f"{sum(pair[1] is not None for pair in pairs)}. Of the dishes both models read, "
            f"{percent(share_same(in_both))} have the same price.",
        ]
        if old:
            lines += [
                "",
                f"{old} of the {len(self.photos) * 2} readings were read with an earlier version "
                "of the instructions, because the photos have been deleted since.",
            ]
        lines += ["", "### Prices the models read differently", ""]
        if different:
            lines += [
                f"{len(different)} in total. This lists up to {MOST_SHOWN}, spread over the "
                "photos. Neither model is known to be right.",
                "",
                f"| Place | Photo | {first} | {second} |",
                "|---|---|---|---|",
            ]
            step = max(len(different) / MOST_SHOWN, 1)
            for i in range(min(len(different), MOST_SHOWN)):
                photo, (a, b) = different[int(i * step)]
                lines.append(
                    f"| {photo.place} | {photo.photo_id[:12]} "
                    f"| {show(a, 'not read')} | {show(b, 'not read')} |"
                )
        else:
            lines.append("None.")
        photos = f"{len(self.photos)} photo{'' if len(self.photos) == 1 else 's'}"
        return Result(
            score=f"{percent(agreement)} agreement on {len(pairs)} prices in {photos}",
            pass_mark=f"{percent(PASS_MARK)} agreement",
            passed=agreement >= PASS_MARK,
            details="\n".join(lines),
        )

    def _to_read(self, stored: Mapping[str, Any]) -> list[tuple[str, RealPhoto]]:
        """Every photo a model has not read with these instructions, unless it is deleted."""
        jobs = []
        for model in self.models:
            now = made_from_hash(model, PHOTO_INSTRUCTIONS)
            for photo in self.photos:
                reading = stored.get(photo.photo_id, {}).get(model)
                gone = reading and not self._file(photo).exists()
                if not gone and (not reading or reading["made_from"] != now):
                    jobs.append((model, photo))
        return jobs

    def _stored(self) -> dict[str, Any]:
        if not self.readings.exists():
            return {}
        stored: dict[str, Any] = json.loads(self.readings.read_text(encoding="utf-8"))
        return stored

    def _file(self, photo: RealPhoto) -> Path:
        return self.folder / f"{photo.photo_id}.jpg"


def _dishes(reading: Mapping[str, Any]) -> list[Priced]:
    return [(name, Decimal(price)) for name, price in reading["dishes"]]
