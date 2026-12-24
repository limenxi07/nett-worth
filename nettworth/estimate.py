"""Estimates the AI calls a refresh needs, before it makes any.

The calls use the Pro plan, so they cost nothing and the limit in limits.yaml is a number of calls.
What they would cost at paid prices is shown too, from the trial's measurements in eval/slice-0.md.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil

from nettworth.review_topics import REVIEWS_PER_CALL as TOPICS_PER_CALL
from nettworth.labelling import REVIEWS_PER_CALL as LABELS_PER_CALL

PHOTOS_WITH_A_PRICE = 0.4  # of the trial's photos, 35% passed the price check
PAGES_PER_WEBSITE = 4  # the trial's 12 websites had 44 pages


@dataclass(frozen=True)
class Work:
    """How much there is to read at one place, at most."""

    reviews: int
    photos: int
    website: bool  # whether its website may be read for a menu
    needs_number: bool  # a stall whose number is not in its address


@dataclass(frozen=True)
class Step:
    name: str
    calls: int
    usd_each: float  # at paid prices


def estimate_ai(places: Sequence[Work]) -> list[Step]:
    reviews = sum(place.reviews for place in places)
    photos = sum(place.photos for place in places)
    with_reviews = sum(place.reviews > 0 for place in places)
    signs = sum(place.photos for place in places if place.needs_number)
    pages = PAGES_PER_WEBSITE * sum(place.website for place in places)
    return [
        Step("Label reviews", ceil(reviews / LABELS_PER_CALL), 0.0010),
        Step("Review topics", ceil(reviews / TOPICS_PER_CALL), 0.0017),
        Step("Read dishes in reviews", with_reviews, 0.0040),
        Step("Join dish names in reviews", with_reviews, 0.0055),
        Step("Aircon in photos", photos, 0.0005),
        Step("Check photos for prices", photos, 0.0005),
        Step("Read menu photos", ceil(photos * PHOTOS_WITH_A_PRICE), 0.0130),
        Step("Read website pages", pages, 0.0205),
        Step("Join dish names in menus", 2 * len(places), 0.0055),
        Step("Cuisines from menus", len(places), 0.0055),
        Step("Stall numbers in photos", signs, 0.0005),
    ]
