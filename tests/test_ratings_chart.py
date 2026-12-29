"""Seam: places and Google's ratings in, the chart out."""

import re
import xml.etree.ElementTree as ET
from datetime import date

from nettworth.ratings_chart import NOTES, Rated, RatingsSection, _shorten, draw, with_both
from nettworth.publish import ROOT

DAY = date(2026, 12, 23)


def circles(chart: str) -> list[tuple[float, float, float]]:
    """Where each circle on the plot is, and its radius. Those in the key have no title."""
    found = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"[^>]*><title>', chart)
    return [(float(x), float(y), float(r)) for x, y, r in found]


def test_a_place_needs_both_ratings() -> None:
    places = [
        {"id": "both", "name": "Both", "reviews_plus": {"rating": 3.4}},
        {"id": "few", "name": "Too few reviews", "reviews_plus": {"rating": None}},
        {"id": "none", "name": "Never rated", "reviews_plus": None},
        {"id": "google", "name": "Google has none", "reviews_plus": {"rating": 4.0}},
    ]
    google = {"both": 3.9, "few": 4.0, "none": 4.0, "google": None}
    assert with_both(places, google) == [Rated("Both", 3.9, 3.4)]


def test_every_place_is_on_the_chart_and_the_counts_are_in_words() -> None:
    rated = [Rated("A & B", 4.0, 3.6), Rated("C", 4.0, 3.6), Rated("D", 4.5, 4.7), Rated("E", 4.5, 4.5)]
    chart = draw(rated, 3, DAY)
    ET.fromstring(chart)  # it is a picture that opens, though a name has an &
    assert len(circles(chart)) == 3
    assert "A &amp; B, C: Google 4.0, Reviews+ 3.6" in chart
    assert "4 places, reviews collected up to 23 December 2026. 3 left out" in chart
    assert "Reviews+ is lower for 2, higher for 1 and the same for 1. The middle gap is -0.2." in chart


def test_a_place_with_equal_ratings_is_on_the_line() -> None:
    [(x, y, _)] = circles(draw([Rated("Same", 4.2, 4.2)], 0, DAY))
    left, bottom, right, top = map(
        float, re.findall(r'd="M(\d+) (\d+)L(\d+) (\d+)"', draw([Rated("Same", 4.2, 4.2)], 0, DAY))[0]
    )
    assert abs((x - left) / (right - left) - (y - bottom) / (top - bottom)) < 0.001


def test_circles_never_overlap_and_the_lists_stay_short_with_200_places() -> None:
    rated = [
        Rated(f"Place {one} " + "long name " * 5, round(3 + one % 21 / 10, 1), round(2 + one * 7 % 31 / 10, 1))
        for one in range(120)
    ] + [Rated(f"Same {one}", 4.5, 4.4) for one in range(80)]
    chart = draw(rated, 0, DAY)
    spots = circles(chart)
    for n, (x, y, r) in enumerate(spots):
        for other_x, other_y, other_r in spots[:n]:
            assert ((x - other_x) ** 2 + (y - other_y) ** 2) ** 0.5 > r + other_r
    rows = [float(y) for y in re.findall(r'<text x="540.0" y="([\d.]+)"', chart)]
    assert len(rows) == 12  # 2 titles and 5 names each
    assert min(b - a for a, b in zip(sorted(rows), sorted(rows)[1:])) >= 20


def test_long_names_are_cut_by_how_wide_they_look() -> None:
    assert _shorten("Gong He Guan") == "Gong He Guan"
    assert _shorten("a" * 40) == "a" * 32 + "…"
    assert _shorten("冰" * 20) == "冰" * 16 + "…"


def test_the_report_shows_the_chart() -> None:
    report = (ROOT / "eval" / "report.md").read_text()
    assert f"| {RatingsSection.title} | See the chart | None | No pass mark |" in report
    assert f"## {RatingsSection.title}\n\n{NOTES}" in report
    assert "](ratings.svg)" in NOTES and (ROOT / "eval" / "ratings.svg").exists()
