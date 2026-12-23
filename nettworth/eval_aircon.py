"""Evaluation section: does the aircon answer match places where it is almost certain?

The test places are stalls in open-air hawker centres (No) and restaurants inside malls (Yes).
Their reviews and photos go through the same prompts and rules as the app's places, except that
the default for the hawker centre or mall is not used. The AI is not told which place it is
reading about.

The reviews and photos are never committed. What the AI said about each one is, in
`eval/aircon/readings.json`, so the report can be written again after they are deleted.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from hashlib import sha256
from itertools import batched
from pathlib import Path
from typing import Any

import yaml

from nettworth import aircon_photos, review_topics
from nettworth.ai import AI, ask_all
from nettworth.aircon import Aircon, AirconAnswer, Evidence, decide_aircon
from nettworth.eval_section import Result, percent
from nettworth.raw import load_reviews
from nettworth.review_topics import REVIEWS_PER_CALL, read_topics
from nettworth.reviews import Photo, Review

PASS_MARK = 0.85

NOTES = """\
Half the places are stalls in two open-air hawker centres, and half are restaurants in basements \
or on upper floors of malls. The right answers come from the kind of building. Nobody visited \
them. They were chosen before their reviews and photos were collected, and the instructions were \
improved only on the trial places.

The AI is not told a place's name or address, but a review or photo may give away where it is. In \
the app, stalls start from No and places in malls from Yes, and need two pieces of evidence to \
contradict that, so this test is harder than real use. It has no places with both kinds of \
seating, which are the hardest to judge.

**The rule changed after a score was seen.** At first an answer needed two pieces of evidence, and \
6 of 6 answers were right with 14 Unknown. The owner then chose to accept one, to have fewer \
Unknowns. That was decided after the first score was seen, though not to raise it, so this is no \
longer a fully independent test. The answers are also few, so one mistake moves the score a lot.

The baseline uses no AI: it looks for "aircon" and similar words in reviews, and for "no" or \
"without" just before them. It goes through the same rules, and cannot see photos."""

# The baseline's words. Chosen before any results were seen, and not adjusted since.
AIRCON_WORDS = ("aircon", "air con", "air-con", "airconditioned", "air conditioning")
NOT_WORDS = {"no", "not", "without", "lack", "non"}


@dataclass(frozen=True)
class KnownPlace:
    place_id: str
    name: str
    where: str
    aircon: Aircon  # the right answer


@dataclass(frozen=True)
class Reading:
    made_from: str  # a hash of the model, instructions, reviews and photos
    model: str  # the version that read them
    reviews: tuple[Evidence, ...]
    photos: tuple[Evidence, ...]
    baseline: tuple[Evidence, ...]  # what keywords alone find in each review


def load_places(path: Path) -> list[KnownPlace]:
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [KnownPlace(**{**row, "aircon": Aircon(row["aircon"])}) for row in rows]


class AirconSection:
    title = "Aircon"

    def __init__(
        self, places: Sequence[KnownPlace], raw: Path, readings: Path, model: str, ai: AI
    ) -> None:
        """`raw` holds the test places' reviews and photos, and `ai` is connected to `model`."""
        self.places, self.raw, self.readings = places, raw, readings
        self.model, self.ai = model, ai

    def calls(self, final: bool) -> int:
        if not final:
            return 0
        stored = _load(self.readings)
        return sum(
            -(-len(self._reviews(place)) // REVIEWS_PER_CALL) + len(self._photos(place))
            for place in self._to_read(stored)
        )

    def run(self, ai: AI, final: bool) -> Result:
        """Uses its own AI, not `ai`, because one model reads both reviews and photos here."""
        pass_mark = f"{percent(PASS_MARK)} of answers other than Unknown"
        if not final:
            return Result(
                "Not run",
                pass_mark,
                False,
                "All the test places are for the final score only, so a tuning run leaves them "
                "out. Improve the instructions on the trial places, with `make labels`.",
            )
        stored = _load(self.readings)
        for place in self._to_read(stored):
            stored[place.place_id] = self._read(place)
            _save(stored, self.readings)
        missing = [place.name for place in self.places if place.place_id not in stored]
        if missing:
            return Result(
                "Not tested",
                pass_mark,
                False,
                f"No reviews are stored for {len(missing)} of {len(self.places)} test places. "
                "Run `make aircon-test-places` first.",
            )

        given = [
            (place, decide_aircon(stored[place.place_id].reviews, stored[place.place_id].photos))
            for place in self.places
        ]
        known = [(place, found) for place, found in given if found.answer is not Aircon.UNKNOWN]
        right = sum(found.answer is place.aircon for place, found in known)
        share = right / len(known) if known else 0.0
        unknown = len(given) - len(known)
        models = sorted({stored[place.place_id].model for place in self.places})
        return Result(
            score=f"{percent(share)}: {right} of {len(known)} answers right, {unknown} Unknown",
            pass_mark=pass_mark,
            passed=bool(known) and share >= PASS_MARK,
            details="\n".join(
                [
                    NOTES,
                    "",
                    f"Reviews and photos were read by {', '.join(models)}.",
                    "",
                    *self._baseline(stored),
                    "",
                    *_table(given),
                ]
            ),
        )

    def _to_read(self, stored: dict[str, Reading]) -> list[KnownPlace]:
        """Places not read with these instructions, unless their reviews are deleted."""
        return [
            place
            for place in self.places
            if load_reviews(self.raw, place.place_id)
            and (
                place.place_id not in stored
                or stored[place.place_id].made_from != self._made_from(place)
            )
        ]

    def _read(self, place: KnownPlace) -> Reading:
        reviews, photos = self._reviews(place), self._photos(place)
        said: dict[str, Aircon] = {}  # by review ID
        shown: dict[str, Aircon] = {}  # by photo ID
        ask_all(
            list(batched(reviews, REVIEWS_PER_CALL)),
            lambda batch: read_topics([review.english for review in batch], self.ai.ask),
            lambda batch, found: said.update(
                {r.review_id: topics.aircon for r, topics in zip(batch, found, strict=True)}
            ),
        )
        ask_all(
            photos,
            lambda photo: aircon_photos.read_aircon(self._file(photo), self.ai.ask_about_file),
            lambda photo, aircon: shown.update({photo.photo_id: aircon}),
        )
        return Reading(
            self._made_from(place),
            self.model,
            tuple(Evidence(r.date, said[r.review_id]) for r in reviews),
            tuple(Evidence(p.date, shown[p.photo_id]) for p in photos),
            tuple(Evidence(r.date, baseline(r.english)) for r in reviews),
        )

    def _reviews(self, place: KnownPlace) -> list[Review]:
        return [r for r in load_reviews(self.raw, place.place_id) if r.english.strip()]

    def _photos(self, place: KnownPlace) -> list[Photo]:
        found = [p for r in load_reviews(self.raw, place.place_id) for p in r.photos]
        return [photo for photo in found if self._file(photo).exists()]

    def _file(self, photo: Photo) -> Path:
        return self.raw / "photos" / f"{photo.photo_id}.jpg"

    def _made_from(self, place: KnownPlace) -> str:
        parts = [review_topics.made_from(r.english, self.model) for r in self._reviews(place)]
        parts += [aircon_photos.made_from(self.model)]
        parts += [photo.photo_id for photo in self._photos(place)]
        return sha256("\n".join(parts).encode()).hexdigest()

    def _baseline(self, stored: dict[str, Reading]) -> list[str]:
        answers = [
            (place, decide_aircon(stored[place.place_id].baseline, []).answer)
            for place in self.places
        ]
        known = [(place, answer) for place, answer in answers if answer is not Aircon.UNKNOWN]
        right = sum(answer is place.aircon for place, answer in known)
        return [
            f"The baseline gave {len(known)} answers other than Unknown, and {right} were right."
        ]


def baseline(text: str) -> Aircon:
    """Judge a review by keywords alone, to show what the AI adds."""
    lower = text.lower()
    for word in AIRCON_WORDS:
        before, found, _ = lower.partition(word)
        if found:
            return Aircon.NO if NOT_WORDS & set(before.split()[-3:]) else Aircon.YES
    return Aircon.UNKNOWN


def _table(given: Sequence[tuple[KnownPlace, AirconAnswer]]) -> list[str]:
    lines = ["| Place | Where | Right answer | AI and rules | Evidence |", "|---|---|---|---|---|"]
    for place, found in given:
        evidence = f"{found.reviews} reviews, {found.photos} photos"
        lines.append(
            f"| {place.name} | {place.where} | {place.aircon} | {found.answer} | {evidence} |"
        )
    return lines


def _load(path: Path) -> dict[str, Reading]:
    if not path.exists():
        return {}
    return {
        place_id: Reading(
            row["made_from"],
            row["model"],
            *(
                tuple(Evidence(date, Aircon(value)) for date, value in row[part])
                for part in ("reviews", "photos", "baseline")
            ),
        )
        for place_id, row in json.loads(path.read_text(encoding="utf-8")).items()
    }


def _save(stored: dict[str, Reading], path: Path) -> None:
    data: dict[str, Any] = {
        place_id: {
            "made_from": reading.made_from,
            "model": reading.model,
            "reviews": [(piece.date, piece.aircon) for piece in reading.reviews],
            "photos": [(piece.date, piece.aircon) for piece in reading.photos],
            "baseline": [(piece.date, piece.aircon) for piece in reading.baseline],
        }
        for place_id, reading in stored.items()
    }
    path.write_text(json.dumps(data, sort_keys=True) + "\n", encoding="utf-8")
