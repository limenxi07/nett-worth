"""Evaluation section: can the date night rule tell romantic restaurants from fast food?

How it works, in four steps:

1. There are 20 test places whose answer is as clear as it can be: 10 restaurants that published
   lists call romantic (right answer: tag), and 10 fast-food or food-court outlets (no tag).
2. The AI scores each place's photos with the same instructions as the app's places. It is not
   told which place a photo is from.
3. The same rule as in the app turns those scores, and the words in reviews, into a tag, no tag or
   "not assessed". Only the Hawker rule is skipped, or every food court would be "right" without
   looking at anything.
4. The score is the share of assessed places that got the right answer. Places that could not be
   assessed are counted separately, because "we do not know" is neither right nor wrong.

Reviews, photos and scores are never committed: scores are internal (spec 6.14). They are kept in
`data/date_night_test_readings.json`, so this computer can write the report again after the photos
are deleted.
"""

import json
from collections.abc import Sequence
from dataclasses import astuple, dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml

from nettworth import date_night_photos
from nettworth.ai import AI, AskAboutFile, ask_all
from nettworth.date_night import (
    NEWEST_REVIEWS,
    DateNight,
    DateNightAnswer,
    PhotoScore,
    decide_date_night,
    suggests_date_night,
)
from nettworth.eval_section import Result, percent
from nettworth.raw import load_reviews
from nettworth.reviews import Photo

PASS_MARK = 0.80

NOTES = """\
**Date night is a matter of taste, and this test compares clear extremes.** Half the places are \
restaurants that at least two published lists call romantic, and half are fast-food outlets and \
food courts. A good score shows that the AI can tell these apart. It does not show that it is \
right about the many ordinary restaurants in between, or that you would agree with it.

The lists, and how the places were picked from them, are in `eval/date_night/places.yaml`. They \
were chosen before their reviews and photos were collected, and the instructions were written \
using only the trial places. One restaurant on two lists, NOX, was left out because guests eat in \
the dark. Nobody visited any of them. The AI is not told a place's name, but a logo or a \
famous view in a photo may give it away.

**The rule changed after a score was seen.** At first only photos counted. That scored 80%, with \
4 of 5 assessed places right and 15 not assessed, and the word search used as a baseline did \
better. So the owner chose to let reviews give the tag too. The words are the baseline's own, \
already known to do well on these 20 places, so this is no longer an independent test. The trial \
places' reviews showed that 2 reviews should be needed and that "not romantic" should not count, \
but it was also known by then that one review had wrongly tagged a fast-food outlet here.

A place gets the tag if its photos pass or 2 reviews suggest a date night. Without either, it \
needs 3 photos that show the place itself, or it is "not assessed" and left out of the score. In \
the app, food courts are never assessed. Here they are, to test the rule itself. **Look at how \
many were assessed before trusting the score:** with only a few, one mistake moves it a lot, and \
it says little about the rest. Fast food is also easier to get right, because a place without a \
tag is the usual answer.

The baseline uses no AI and no photos. It gives a place the tag if even one of its reviews has \
"romantic", "date night", "anniversary" or "candlelit", even in "not romantic"."""

# The baseline's words. Chosen before any results were seen, and not adjusted since.
ROMANTIC_WORDS = ("romantic", "date night", "anniversary", "candlelit")


@dataclass(frozen=True)
class KnownPlace:
    place_id: str
    name: str
    kind: str
    date_night: bool  # the right answer


@dataclass(frozen=True)
class Reading:
    made_from: str  # a hash of the model, instructions, photos and reviews
    model: str  # the version that scored the photos
    photos: tuple[PhotoScore | None, ...]  # None is a photo that does not show the place
    reviews: int  # how many suggest a date night, by the app's rule
    baseline: bool  # whether words alone would give it the tag


def load_places(path: Path) -> list[KnownPlace]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    romantic = [
        KnownPlace(row["place_id"], row["name"], f"Romantic: {', '.join(row['listed_in'])}", True)
        for row in data["romantic"]
    ]
    ordinary = [
        KnownPlace(row["place_id"], row["name"], row["kind"], False) for row in data["ordinary"]
    ]
    return romantic + ordinary


class DateNightSection:
    title = "Date night"

    def __init__(
        self,
        places: Sequence[KnownPlace],
        raw: Path,
        readings: Path,
        model: str,
        ask: AskAboutFile,
    ) -> None:
        """`raw` holds the test places' reviews and photos, and `ask` is connected to `model`."""
        self.places, self.raw, self.readings = places, raw, readings
        self.model, self.ask = model, ask

    def calls(self, final: bool) -> int:
        if not final:
            return 0
        return sum(len(self._photos(place)) for place in self._to_read(_load(self.readings)))

    def run(self, ai: AI, final: bool) -> Result:
        """Uses its own model, not `ai`, whose photo reader is the one for menus."""
        pass_mark = f"{percent(PASS_MARK)} of assessed places"
        if not final:
            return Result(
                "Not run",
                pass_mark,
                False,
                "All the test places are for the final score only, so a tuning run leaves them "
                "out. Improve the instructions on the trial places, with `make date-night`.",
            )
        stored = _load(self.readings)
        for place in self._to_read(stored):
            stored[place.place_id] = self._read(place)
            _save(stored, self.readings)
        for place in self.places:  # words cost nothing to look for again, if the rule changed
            if place.place_id in stored and self._texts(place):
                found_words = self._words(place)
                stored[place.place_id] = replace(stored[place.place_id], **found_words)
        _save(stored, self.readings)
        missing = [place.name for place in self.places if place.place_id not in stored]
        if missing:
            return Result(
                "Not tested",
                pass_mark,
                False,
                f"No reviews are stored for {len(missing)} of {len(self.places)} test places. "
                "Run `make date-night-test-places` first.",
            )

        answers = {
            place.place_id: _decide(stored[place.place_id], reviews=stored[place.place_id].reviews)
            for place in self.places
        }
        photos_alone = {
            place.place_id: _decide(stored[place.place_id], reviews=0).answer
            for place in self.places
        }
        baseline = {
            place.place_id: DateNight.YES if stored[place.place_id].baseline else DateNight.NO
            for place in self.places
        }
        score = _score(self.places, {id_: found.answer for id_, found in answers.items()})
        tagged = [p for p in self.places if answers[p.place_id].answer is DateNight.YES]
        romantic = [place for place in self.places if place.date_night]
        tagged_romantic = sum(place.date_night for place in tagged)
        ordinary = len(self.places) - len(romantic)
        models = sorted({stored[place.place_id].model for place in self.places})
        return Result(
            score=(
                f"{percent(score.share)}: {score.right} of {score.assessed} assessed places right, "
                f"{score.left_out} not assessed"
            ),
            pass_mark=pass_mark,
            passed=score.assessed > 0 and score.share >= PASS_MARK,
            details="\n".join(
                [
                    NOTES,
                    "",
                    f"Photos were read by {', '.join(models)}.",
                    "",
                    f"The tag went to {tagged_romantic} of {len(romantic)} romantic places and "
                    f"{len(tagged) - tagged_romantic} of {ordinary} ordinary ones.",
                    "",
                    "| Method | Score |",
                    "|---|---|",
                    f"| Photos and reviews, as in the app | {_describe(score)} |",
                    f"| Photos alone | {_describe(_score(self.places, photos_alone))} |",
                    "| Baseline, words in reviews | "
                    f"{_describe(_score(self.places, baseline))} |",
                    "",
                    f"Wrong: {', '.join(score.wrong) or 'none'}.",
                    "",
                    *_table(self.places, answers, photos_alone, baseline, stored),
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
        photos = self._photos(place)
        scores: dict[str, PhotoScore | None] = {}  # by photo ID
        ask_all(
            photos,
            lambda photo: date_night_photos.read_photo(self._file(photo), self.ask),
            lambda photo, score: scores.update({photo.photo_id: score}),
        )
        return Reading(
            self._made_from(place),
            self.model,
            tuple(scores[photo.photo_id] for photo in photos),
            **self._words(place),
        )

    def _words(self, place: KnownPlace) -> dict[str, Any]:
        texts = self._texts(place)  # newest first
        return {
            "reviews": sum(suggests_date_night(text) for text in texts[:NEWEST_REVIEWS]),
            "baseline": any(says_romantic(text) for text in texts),
        }

    def _texts(self, place: KnownPlace) -> list[str]:
        return [review.english for review in load_reviews(self.raw, place.place_id)]

    def _photos(self, place: KnownPlace) -> list[Photo]:
        found = [p for r in load_reviews(self.raw, place.place_id) for p in r.photos]
        return [photo for photo in found if self._file(photo).exists()]

    def _file(self, photo: Photo) -> Path:
        return self.raw / "photos" / f"{photo.photo_id}.jpg"

    def _made_from(self, place: KnownPlace) -> str:
        parts = [date_night_photos.made_from(self.model), *self._texts(place)]
        parts += [photo.photo_id for photo in self._photos(place)]
        return sha256("\n".join(parts).encode()).hexdigest()


def says_romantic(text: str) -> bool:
    """Judge a review by its words alone, to show what the AI adds."""
    return any(word in text.lower() for word in ROMANTIC_WORDS)


@dataclass(frozen=True)
class Score:
    right: int
    wrong: tuple[str, ...]  # names of places
    left_out: int

    @property
    def assessed(self) -> int:
        return self.right + len(self.wrong)

    @property
    def share(self) -> float:
        return self.right / self.assessed if self.assessed else 0.0


def _decide(reading: Reading, reviews: int) -> DateNightAnswer:
    return decide_date_night([photo for photo in reading.photos if photo], reviews)


def _score(places: Sequence[KnownPlace], answers: dict[str, DateNight]) -> Score:
    assessed = [p for p in places if answers[p.place_id] is not DateNight.NOT_ASSESSED]
    wrong = [p.name for p in assessed if (answers[p.place_id] is DateNight.YES) != p.date_night]
    return Score(len(assessed) - len(wrong), tuple(wrong), len(places) - len(assessed))


def _describe(score: Score) -> str:
    if not score.assessed:
        return "none assessed"
    counts = f"{score.right} of {score.assessed} right, {score.left_out} not assessed"
    return f"{percent(score.share)}: {counts}"


def _table(
    places: Sequence[KnownPlace],
    answers: dict[str, DateNightAnswer],
    photos_alone: dict[str, DateNight],
    baseline: dict[str, DateNight],
    stored: dict[str, Reading],
) -> list[str]:
    lines = [
        "| Place | Kind | Right answer | Photos and reviews | Photos alone | Baseline "
        "| Photos used | Reviews that suggest it |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for place in places:
        found = answers[place.place_id]
        right = DateNight.YES if place.date_night else DateNight.NO
        lines.append(
            f"| {place.name} | {place.kind} | {right} | {found.answer} "
            f"| {photos_alone[place.place_id]} | {baseline[place.place_id]} "
            f"| {found.photos} of {len(stored[place.place_id].photos)} | {found.reviews} |"
        )
    return lines


def _load(path: Path) -> dict[str, Reading]:
    if not path.exists():
        return {}
    return {
        place_id: Reading(
            row["made_from"],
            row["model"],
            tuple(PhotoScore(*points) if points else None for points in row["photos"]),
            row["reviews"],
            row["baseline"],
        )
        for place_id, row in json.loads(path.read_text(encoding="utf-8")).items()
    }


def _save(stored: dict[str, Reading], path: Path) -> None:
    data: dict[str, Any] = {
        place_id: {
            "made_from": reading.made_from,
            "model": reading.model,
            "photos": [astuple(score) if score else None for score in reading.photos],
            "reviews": reading.reviews,
            "baseline": reading.baseline,
        }
        for place_id, reading in stored.items()
    }
    path.write_text(json.dumps(data, sort_keys=True) + "\n", encoding="utf-8")
