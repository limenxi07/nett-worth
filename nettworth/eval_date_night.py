"""Evaluation section: can the date night rule tell romantic restaurants from fast food?

How it works, in three steps:

1. There are 20 test places whose answer is as clear as it can be: 10 restaurants that published
   lists call romantic (right answer: tag), and 10 fast-food or food-court outlets (no tag).
2. The same rule as in the app reads each place's reviews and gives a tag or no tag. Only the
   Hawker rule is skipped, or every food court would be "right" without reading anything.
3. The score is the share of places that got the right answer.

Reviews are never committed. How many suggest a date night is kept for each place in
`data/date_night_test_readings.json`, so this computer can write the report again after the
reviews are deleted.
"""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from nettworth.ai import AI
from nettworth.date_night import NEWEST_REVIEWS, DateNight, decide_date_night, suggests_date_night
from nettworth.eval_section import Result, percent
from nettworth.raw import load_reviews

PASS_MARK = 0.80

NOTES = """\
**Date night is a matter of taste, and this test compares clear extremes.** Half the places are \
restaurants that at least two published lists call romantic, and half are fast-food outlets and \
food courts. A good score shows that the rule can tell these apart. It does not show that it is \
right about the many ordinary restaurants in between, or that you would agree with it.

A place gets the tag if at least 2 of its newest 60 reviews say "romantic", "date night", \
"anniversary" or "candlelit". "Not romantic" does not count. No AI is used.

**The rule was chosen after scores on these places were seen, so this is not an independent \
test.** At first an AI scored photos of the room. That got 4 of 5 places right, and could not \
judge the other 15, because customers mostly photograph food. A search for these words was the \
baseline, and did better. The owner first let either one give the tag, then dropped photos, \
because they gave no place a tag that its reviews did not.

The lists, and how the places were picked from them, are in `eval/date_night/places.yaml`. They \
were chosen before anything about them was collected. One restaurant on two lists, NOX, was left \
out because guests eat in the dark, which photos could not show. Nobody visited any of them. In \
the app, food courts never get the tag. Here they are judged, to test the rule itself. There are \
only 20 places, so one mistake moves the score by 5 points."""


@dataclass(frozen=True)
class KnownPlace:
    place_id: str
    name: str
    kind: str
    date_night: bool  # the right answer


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

    def __init__(self, places: Sequence[KnownPlace], raw: Path, readings: Path) -> None:
        """`raw` holds the test places' reviews. `readings` keeps what they said."""
        self.places, self.raw, self.readings = places, raw, readings

    def calls(self, final: bool) -> int:
        return 0

    def run(self, ai: AI, final: bool) -> Result:
        pass_mark = f"{percent(PASS_MARK)} of places"
        if not final:
            return Result(
                "Not run",
                pass_mark,
                False,
                "All the test places are for the final score only, so a tuning run leaves them "
                "out. Improve the rule on the trial places, with `make date-night`.",
            )
        suggesting = self._read()
        missing = sum(place.place_id not in suggesting for place in self.places)
        if missing:
            return Result(
                "Not tested",
                pass_mark,
                False,
                f"No reviews are stored for {missing} of {len(self.places)} test places. "
                "Run `make date-night-test-places` first.",
            )

        def right(tagged: Callable[[int], bool]) -> list[KnownPlace]:
            return [p for p in self.places if tagged(suggesting[p.place_id]) == p.date_night]

        def describe(places: Sequence[KnownPlace]) -> str:
            share = percent(len(places) / len(self.places))
            return f"{share}: {len(places)} of {len(self.places)} right"

        correct = right(_has_tag)
        tagged = [place for place in self.places if _has_tag(suggesting[place.place_id])]
        tagged_romantic = sum(place.date_night for place in tagged)
        romantic = sum(place.date_night for place in self.places)
        wrong = [place.name for place in self.places if place not in correct]
        share = len(correct) / len(self.places)
        return Result(
            score=f"{percent(share)}: {len(correct)} of {len(self.places)} places right",
            pass_mark=pass_mark,
            passed=share >= PASS_MARK,
            details="\n".join(
                [
                    NOTES,
                    "",
                    f"The tag went to {tagged_romantic} of {romantic} romantic places and "
                    f"{len(tagged) - tagged_romantic} of {len(self.places) - romantic} "
                    "ordinary ones.",
                    "",
                    "| Rule | Score |",
                    "|---|---|",
                    f"| 2 reviews, as in the app | {describe(correct)} |",
                    f"| 1 review is enough | {describe(right(lambda count: count >= 1))} |",
                    f"| Never give the tag | {describe(right(lambda count: False))} |",
                    "",
                    f"Wrong: {', '.join(wrong) or 'none'}.",
                    "",
                    "| Place | Kind | Right answer | The rule's answer |",
                    "|---|---|---|---|",
                    *(
                        f"| {place.name} | {place.kind} "
                        f"| {DateNight.YES if place.date_night else DateNight.NO} "
                        f"| {decide_date_night(suggesting[place.place_id])} |"
                        for place in self.places
                    ),
                ]
            ),
        )

    def _read(self) -> dict[str, int]:
        """How many reviews suggest a date night, by place ID. Kept for when they are deleted."""
        found: dict[str, int] = {}
        if self.readings.exists():
            found = json.loads(self.readings.read_text(encoding="utf-8"))
        for place in self.places:
            reviews = load_reviews(self.raw, place.place_id)[:NEWEST_REVIEWS]  # newest first
            if reviews:
                found[place.place_id] = sum(suggests_date_night(r.english) for r in reviews)
        self.readings.write_text(json.dumps(found, sort_keys=True) + "\n", encoding="utf-8")
        return found


def _has_tag(suggesting: int) -> bool:
    return decide_date_night(suggesting) is DateNight.YES
