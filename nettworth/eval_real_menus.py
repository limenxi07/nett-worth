"""Evaluation section: do two different AI models read the same prices in real menu photos?

Nobody has written down the right prices for these photos, so this measures agreement, not how
often the AI is right. The photos are never committed. What each model read is kept in
`eval/menus/real_readings.json`, so the report can be written again after they are deleted.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

import yaml

from nettworth.ai import AI, AskAboutFile, ask_all
from nettworth.compare_menus import Pair, Priced, pair_dishes, same_price, share_same, show
from nettworth.eval_section import Result, percent
from nettworth.menu_reading import PHOTO_INSTRUCTIONS, made_from_hash, read_file
from nettworth.menus import PhotoReading

PASS_MARK = 0.9
MOST_SHOWN = 20

NOTES = """\
Two AI models read the same real photos, each without seeing the other's answers. This is \
agreement, not a measure of how often they are right: both can be wrong in the same way. That is \
more likely here because one company, Anthropic, made both models.

A dish that only one model read counts as a disagreement. So does a dish the models named very \
differently, such as two translations of one Chinese name, even if the price is the same. The photos come from the trial places, \
and were chosen because the first model had already found prices in them. So a menu it cannot read \
at all is not in this test. Some photos show the same board."""


@dataclass(frozen=True)
class RealPhoto:
    photo_id: str
    place: str


def load_photos(path: Path) -> list[RealPhoto]:
    return [RealPhoto(**photo) for photo in yaml.safe_load(path.read_text(encoding="utf-8"))]


@dataclass(frozen=True)
class StoredReading:
    """What one model read in one photo."""

    made_from: str  # a hash of the model and instructions
    dishes: tuple[Priced, ...]


# By photo ID, then by the model's name.
Readings = dict[str, dict[str, StoredReading]]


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
        return len(self._to_read(_load(self.readings)))

    def run(self, ai: AI, final: bool) -> Result:
        """The same in both kinds of run. It uses its own two models, not `ai`."""
        stored = _load(self.readings)

        def read(job: tuple[str, RealPhoto]) -> PhotoReading:
            model, photo = job
            return read_file(self._file(photo), PHOTO_INSTRUCTIONS, self.models[model])

        def save(job: tuple[str, RealPhoto], reading: PhotoReading) -> None:
            model, photo = job
            dishes = tuple((item.name, item.price) for item in reading.items)
            stored.setdefault(photo.photo_id, {})[model] = StoredReading(_now(model), dishes)
            _save(stored, self.readings)

        ask_all(self._to_read(stored), read, save)

        first, second = self.models
        found = [
            (photo, pair)
            for photo in self.photos
            for pair in pair_dishes(
                stored[photo.photo_id][first].dishes, stored[photo.photo_id][second].dishes
            )
        ]
        pairs = [pair for _, pair in found]
        agreement = share_same(pairs)
        photos = f"{len(self.photos)} photo{'' if len(self.photos) == 1 else 's'}"
        details = [NOTES, "", *self._scores(pairs), *self._outdated(stored), ""]
        return Result(
            score=f"{percent(agreement)} agreement on {len(pairs)} prices in {photos}",
            pass_mark=f"{percent(PASS_MARK)} agreement",
            passed=agreement >= PASS_MARK,
            details="\n".join([*details, *self._different(found)]),
        )

    def _to_read(self, stored: Readings) -> list[tuple[str, RealPhoto]]:
        """Every photo a model has not read with these instructions, unless it is deleted."""
        jobs = []
        for model in self.models:
            for photo in self.photos:
                reading = stored.get(photo.photo_id, {}).get(model)
                if not reading or (
                    reading.made_from != _now(model) and self._file(photo).exists()
                ):
                    jobs.append((model, photo))
        return jobs

    def _scores(self, pairs: Sequence[Pair]) -> list[str]:
        first, second = self.models
        in_both = [pair for pair in pairs if None not in pair]
        return [
            f"{first} read {sum(pair[0] is not None for pair in pairs)} prices and {second} read "
            f"{sum(pair[1] is not None for pair in pairs)}. Of the dishes both models read, "
            f"{percent(share_same(in_both))} have the same price."
        ]

    def _outdated(self, stored: Readings) -> list[str]:
        count = sum(
            stored[photo.photo_id][model].made_from != _now(model)
            for photo in self.photos
            for model in self.models
        )
        if not count:
            return []
        return [
            "",
            f"{count} of the {len(self.photos) * 2} readings were read with an earlier version "
            "of the instructions, because the photos have been deleted since.",
        ]

    def _different(self, found: Sequence[tuple[RealPhoto, Pair]]) -> list[str]:
        different = [(photo, pair) for photo, pair in found if not same_price(pair)]
        lines = ["### Prices the models read differently", ""]
        if not different:
            return [*lines, "None."]
        first, second = self.models
        step = max(len(different) / MOST_SHOWN, 1)
        shown = [different[int(i * step)] for i in range(min(len(different), MOST_SHOWN))]
        return [
            *lines,
            f"{len(different)} in total. This lists up to {MOST_SHOWN}, spread over the photos. "
            "Neither model is known to be right.",
            "",
            f"| Place | Photo | {first} | {second} |",
            "|---|---|---|---|",
            *(
                f"| {photo.place} | {photo.photo_id[:12]} "
                f"| {show(a, 'not read')} | {show(b, 'not read')} |"
                for photo, (a, b) in shown
            ),
        ]

    def _file(self, photo: RealPhoto) -> Path:
        return self.folder / f"{photo.photo_id}.jpg"


def _now(model: str) -> str:
    """What `made_from` is for a reading made today."""
    return made_from_hash(model, PHOTO_INSTRUCTIONS)


def _load(path: Path) -> Readings:
    if not path.exists():
        return {}
    return {
        photo_id: {
            model: StoredReading(
                reading["made_from"],
                tuple((name, Decimal(price)) for name, price in reading["dishes"]),
            )
            for model, reading in models.items()
        }
        for photo_id, models in json.loads(path.read_text(encoding="utf-8")).items()
    }


def _save(stored: Readings, path: Path) -> None:
    data = {
        photo_id: {model: asdict(reading) for model, reading in models.items()}
        for photo_id, models in stored.items()
    }
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True, default=str)
    path.write_text(text + "\n", encoding="utf-8")
