"""Which listings become places in the app, and which are used in the trial."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from nettworth.areas import Areas, HawkerCentre
from nettworth.listings import Listing

MIN_REVIEWS = 100
MIN_REVIEWS_HAWKER = 20
MAX_STALLS, MAX_OTHERS = 60, 140
TRIAL_STALLS, TRIAL_OTHERS = 8, 12

# Google's main category must contain one of these words...
FOOD_WORDS = {
    "restaurant", "hawker", "cafe", "coffee", "bar", "pub", "bistro", "bakery", "dessert",
    "tea", "juice", "deli", "diner", "eatery", "brasserie", "gastropub", "izakaya", "food",
    "noodle", "soup", "sandwich", "salad", "ice", "cake", "pastry", "patisserie", "donut",
    "bagel", "creperie", "steak", "kopitiam", "grill", "pie", "takeaway", "takeout", "brewpub",
}  # fmt: skip
# ...and not be one of these, which hold other businesses or sell groceries.
NOT_A_PLACE_TO_EAT = {
    "hawker center", "hawker centre", "food court", "food manufacturer", "food products supplier",
}  # fmt: skip


@dataclass(frozen=True)
class Candidate:
    """A listing that qualifies. `hawker_centre` is None for other places."""

    listing: Listing
    hawker_centre: str | None


def find_candidates(listings: Iterable[Listing], areas: Areas) -> list[Candidate]:
    """Keep open food businesses in the area that have enough reviews."""
    candidates = []
    for listing in listings:
        centre = _hawker_centre_of(listing, areas.hawker_centres)
        in_area = centre or any(s.contains(listing.lat, listing.lon) for s in areas.stations)
        needed = MIN_REVIEWS_HAWKER if centre else MIN_REVIEWS
        if (
            in_area
            and listing.review_count >= needed
            and _serves_food(listing)
            and not _is_closed(listing)
        ):
            candidates.append(Candidate(listing, centre))
    return candidates


def pick_places(candidates: Iterable[Candidate]) -> list[Candidate]:
    """Take the most-reviewed 60 stalls and 140 others.

    If either group falls short, the other takes its unused spaces.
    """
    stalls, others = _split_by_reviews(candidates)
    spare_from_others = max(0, MAX_OTHERS - len(others))
    spare_from_stalls = max(0, MAX_STALLS - len(stalls))
    return stalls[: MAX_STALLS + spare_from_others] + others[: MAX_OTHERS + spare_from_stalls]


def pick_trial_places(places: Iterable[Candidate]) -> list[Candidate]:
    """Pick 8 stalls and 12 others, evenly spaced from most to least reviewed.

    Taking only the most-reviewed places would make the trial look better than the
    full set of 200 would turn out to be.
    """
    stalls, others = _split_by_reviews(places)
    if len(stalls) < TRIAL_STALLS or len(others) < TRIAL_OTHERS:
        raise ValueError(
            f"The trial needs {TRIAL_STALLS} hawker stalls and {TRIAL_OTHERS} others, "
            f"but only {len(stalls)} and {len(others)} qualify."
        )
    return _evenly_spaced(stalls, TRIAL_STALLS) + _evenly_spaced(others, TRIAL_OTHERS)


def _split_by_reviews(places: Iterable[Candidate]) -> tuple[list[Candidate], list[Candidate]]:
    """Split into stalls and others, most reviews first. Ties are ordered by ID."""
    ranked = sorted(places, key=lambda p: (-p.listing.review_count, p.listing.place_id))
    return [p for p in ranked if p.hawker_centre], [p for p in ranked if not p.hawker_centre]


def _evenly_spaced(places: list[Candidate], count: int) -> list[Candidate]:
    """Pick `count` places, always including the first and the last."""
    last = len(places) - 1
    return [places[i * last // (count - 1)] for i in range(count)]


def _serves_food(listing: Listing) -> bool:
    if not listing.categories:
        return False
    category = listing.categories[0].lower()
    words = set(re.findall(r"[a-zé]+", category))
    return bool(words & FOOD_WORDS) and category not in NOT_A_PLACE_TO_EAT


def _is_closed(listing: Listing) -> bool:
    """True if Google shows "Closed" on every day of the week.

    gosom does not report "Permanently closed" or "Temporarily closed", so a business with
    those labels but normal or missing hours is not caught here.
    """
    return bool(listing.hours) and all(times == ["Closed"] for times in listing.hours.values())


def _hawker_centre_of(listing: Listing, centres: Iterable[HawkerCentre]) -> str | None:
    """Name the listed hawker centre this stall is in, if any.

    Being nearby is not enough, because restaurants line the streets around each centre.
    Postal code alone is not enough either, because Google has some stalls' codes wrong.
    So a stall must be nearby and have at least one other clue.
    """
    for centre in centres:
        text = f"{listing.name} {listing.address}".lower()
        if centre.contains(listing.lat, listing.lon) and (
            listing.postal_code == centre.postal_code
            or any(name.lower() in text for name in (centre.name, *centre.aliases))
            or "Hawker Stall" in listing.categories
        ):
            return centre.name
    return None
