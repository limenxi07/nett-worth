"""`make ratings-chart`: draw Reviews+ against Google's rating for every place. Uses no AI.

Reviews+ comes from the app's data file. Google's rating is not published, so it comes from the
stored listings. `make eval` draws the chart too, and puts it in its report.

Every number is in the picture, not in the report's words, so drawing it again after a refresh
never leaves the report out of date.
"""

import json
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from html import escape
from math import floor, sqrt
from statistics import median
from typing import Any
from unicodedata import east_asian_width

from nettworth.ai import AI
from nettworth.eval_section import Result
from nettworth.publish import OUTPUT as PLACES
from nettworth.publish import ROOT
from nettworth.reviews_plus import FEWEST_FOR_A_RATING
from nettworth.store import ListingStore

DATABASE = ROOT / "data" / "nettworth.sqlite"
CHART = ROOT / "eval" / "ratings.svg"

NOTES = f"""\
![Reviews+ against Google's rating, one circle for each spot on the chart](ratings.svg)

This only describes the places in the app. It has no pass mark, because neither rating is the right \
answer. Each circle is one or more places with the same two ratings, and a bigger circle is more \
places. On the line, both ratings are the same. Below it, Reviews+ is lower than Google's rating.

The two ratings differ in two ways. Reviews+ leaves out blank, low-detail and freebie reviews. It \
also uses only the newest 50 that count, while Google uses reviews from every year. So a gap can \
mean that a place has changed, not that its Google reviews are poor. A place is left out if it has \
under {FEWEST_FOR_A_RATING} reviews that count, or if Google gives it no rating. The chart says how \
many are.

`make ratings-chart` draws it again from the latest data, without AI."""

# The picture's size and colours. It has a white background, so it reads the same in dark mode.
WIDTH, HEIGHT = 900, 580
LEFT, TOP, SIDE = 64, 104, 420  # the square plot
LIST_LEFT = 540  # the names beside it
INK, GREY, GRID, BLUE = "#191919", "#666666", "#e6e6e6", "#257de0"
LISTED = 5  # names in each list
NAME_WIDTH = 32  # letters. A Chinese character is as wide as two
BIGGEST_DOT = 5.0  # the radius for one place, made smaller if many places share a spot


@dataclass(frozen=True)
class Rated:
    name: str
    google: float
    ours: float

    @property
    def gap(self) -> float:
        """Below 0 if Reviews+ is lower. Both have one decimal place, so this does too."""
        return round(self.ours - self.google, 1)


class RatingsSection:
    """The chart, as a section of `eval/report.md`."""

    title = "Reviews+ against Google's rating"

    def calls(self, final: bool) -> int:
        return 0

    def run(self, ai: AI, final: bool) -> Result:
        main()
        return Result(score="See the chart", pass_mark="None", passed=None, details=NOTES)


def main() -> None:
    places = json.loads(PLACES.read_text())["places"]
    google = {listing.place_id: listing.rating for listing in ListingStore(DATABASE).all()}
    rated = with_both(places, google)
    updated = max(place["reviews_plus"]["updated"] for place in places if place["reviews_plus"])
    CHART.write_text(draw(rated, len(places) - len(rated), date.fromisoformat(updated)))
    print(f"{len(rated)} places drawn, {len(places) - len(rated)} left out. Written to {CHART}")


def with_both(places: Sequence[Any], google: Mapping[str, float | None]) -> list[Rated]:
    """The places that have both ratings."""
    rated = []
    for place in places:
        ours, theirs = (place["reviews_plus"] or {}).get("rating"), google.get(place["id"])
        if ours is not None and theirs is not None:
            rated.append(Rated(place["name"], theirs, ours))
    return rated


def draw(rated: Sequence[Rated], left_out: int, updated: date) -> str:
    """The chart as an SVG picture."""
    if not rated:
        raise ValueError("No place has both ratings.")
    # Both sides start at the same rating, so the line where they are equal is the diagonal.
    lowest = floor(min(min(one.google, one.ours) for one in rated) * 2) / 2
    lowest = min(lowest, 4.5)
    scale = SIDE / (5 - lowest)

    def x(rating: float) -> float:
        return LEFT + (rating - lowest) * scale

    def y(rating: float) -> float:
        return TOP + SIDE - (rating - lowest) * scale

    spots: dict[tuple[float, float], list[str]] = defaultdict(list)
    for one in rated:
        spots[one.google, one.ours].append(one.name)
    most = max(map(len, spots.values()))
    # Ratings are 0.1 apart, so with this radius the circles of neighbouring spots never overlap.
    dot = min(BIGGEST_DOT, (scale / 10 / 2 - 1) / sqrt(most))

    ticks = [lowest + step / 2 for step in range(round((5 - lowest) * 2) + 1)]
    lower = sum(one.gap < 0 for one in rated)
    higher = sum(one.gap > 0 for one in rated)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" font-family="system-ui, sans-serif" font-size="13">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="white"/>',
        _text(24, 34, "Reviews+ against Google's rating", size=20, bold=True),
        _text(
            24,
            56,
            f"{len(rated)} {_places(len(rated))}, reviews collected up to {updated.day} "
            f"{updated:%B %Y}. {left_out} left out for not enough data.",
            GREY,
        ),
        _text(
            24,
            76,
            f"Reviews+ is lower for {lower}, higher for {higher} and the same for "
            f"{len(rated) - lower - higher}. The middle gap is "
            f"{_signed(median(one.gap for one in rated))}.",
            GREY,
        ),
    ]
    for tick in ticks:
        parts += [
            f'<path d="M{x(tick):.1f} {TOP}V{TOP + SIDE}M{LEFT} {y(tick):.1f}H{LEFT + SIDE}" '
            f'stroke="{GRID}"/>',
            _text(x(tick), TOP + SIDE + 20, f"{tick:.1f}", GREY, anchor="middle"),
            _text(LEFT - 10, y(tick) + 4, f"{tick:.1f}", GREY, anchor="end"),
        ]
    parts += [
        _text(LEFT + SIDE / 2, TOP + SIDE + 42, "Google's rating", anchor="middle"),
        f'<g transform="translate(22 {TOP + SIDE / 2}) rotate(-90)">'
        f"{_text(0, 0, 'Reviews+', anchor='middle')}</g>",
        f'<path d="M{LEFT} {TOP + SIDE}L{LEFT + SIDE} {TOP}" stroke="{GREY}" '
        'stroke-dasharray="4 4"/>',
        _text(LEFT + 12, TOP + 20, "Reviews+ higher", GREY),
        _text(LEFT + SIDE - 12, TOP + SIDE - 14, "Reviews+ lower", GREY, anchor="end"),
    ]
    for (theirs, ours), names in sorted(spots.items()):
        # A browser shows the title when the mouse is over the circle, if the file is opened alone.
        parts.append(
            f'<circle cx="{x(theirs):.1f}" cy="{y(ours):.1f}" r="{dot * sqrt(len(names)):.1f}" '
            f'fill="{BLUE}"><title>{escape(", ".join(sorted(names)))}: '
            f"Google {theirs:.1f}, Reviews+ {ours:.1f}</title></circle>"
        )

    by_gap = sorted(rated, key=lambda one: (one.gap, one.name))
    parts += _names(TOP + 14, "Reviews+ furthest below", [one for one in by_gap if one.gap < 0])
    parts += _names(TOP + 184, "Reviews+ furthest above", [one for one in by_gap[::-1] if one.gap > 0])
    if most > 1:
        for place, count in enumerate((1, most)):
            row = TOP + 372 + place * 26
            parts += [
                f'<circle cx="{LIST_LEFT + 14}" cy="{row}" r="{dot * sqrt(count):.1f}" fill="{BLUE}"/>',
                _text(LIST_LEFT + 36, row + 4, f"{count} {_places(count)} at one spot", GREY),
            ]
    return "\n".join([*parts, "</svg>", ""])


def _names(top: float, title: str, rated: Sequence[Rated]) -> list[str]:
    """A short list, however many places there are, so the names never run into each other."""
    google, ours = WIDTH - 92, WIDTH - 24
    parts = [
        _text(LIST_LEFT, top, title, bold=True),
        _text(google, top, "Google", GREY, anchor="end"),
        _text(ours, top, "Reviews+", GREY, anchor="end"),
    ]
    for row, one in enumerate(rated[:LISTED], start=1):
        parts += [
            _text(LIST_LEFT, top + row * 24, _shorten(one.name)),
            _text(google, top + row * 24, f"{one.google:.1f}", anchor="end"),
            _text(ours, top + row * 24, f"{one.ours:.1f}", anchor="end"),
        ]
    return parts if rated else [*parts, _text(LIST_LEFT, top + 24, "None", GREY)]


def _text(
    x: float, y: float, words: str, colour: str = INK, *, size: int = 13, bold: bool = False,
    anchor: str = "start",
) -> str:  # fmt: skip
    weight = ' font-weight="600"' if bold else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{colour}" font-size="{size}"{weight} '
        f'text-anchor="{anchor}">{escape(words)}</text>'
    )


def _shorten(name: str) -> str:
    width, kept = 0, ""
    for letter in name:
        width += 2 if east_asian_width(letter) in "WF" else 1
        if width > NAME_WIDTH:
            return kept.rstrip() + "…"
        kept += letter
    return name


def _signed(gap: float) -> str:
    return "0" if round(gap, 2) == 0 else f"{gap:+.2f}".rstrip("0").rstrip(".")


def _places(count: int) -> str:
    return "place" if count == 1 else "places"


if __name__ == "__main__":
    main()
