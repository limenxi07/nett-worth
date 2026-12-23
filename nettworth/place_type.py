"""Place type: exactly one of Hawker, Bar, Cafe or Restaurant (spec 6.12)."""

import re
from enum import StrEnum

from nettworth.listings import Listing

HAWKER_CATEGORIES = {"hawker stall", "hawker center", "hawker centre", "food court", "kopitiam"}
HAWKER_ADDRESS = re.compile(r"hawker cent(re|er)|food cent(re|er)|food court|kopitiam")
BAR_WORDS = {"bar", "pub", "gastropub", "brewpub", "brewery", "taproom", "lounge"}
# "Bar & grill", "Oyster bar restaurant" and "Salad bar" say "bar" but are not for drinking.
NOT_BAR_WORDS = {
    "restaurant", "grill", "salad", "snack", "juice", "sushi", "dessert", "coffee", "espresso",
    "tea",
}  # fmt: skip
CAFE_WORDS = {
    "cafe", "café", "coffee", "espresso", "tea", "bakery", "patisserie", "pastry", "cake",
    "dessert", "ice", "gelato", "bagel", "donut", "chocolate",
}  # fmt: skip


class PlaceType(StrEnum):
    HAWKER = "Hawker"
    BAR = "Bar"
    CAFE = "Cafe"
    RESTAURANT = "Restaurant"


def place_type(listing: Listing, hawker_centre: str | None) -> PlaceType:
    """The first rule that fits. `hawker_centre` names the listed centre a stall is in, if any."""
    categories = [category.lower() for category in listing.categories]
    if (
        hawker_centre
        or HAWKER_CATEGORIES & set(categories)
        or HAWKER_ADDRESS.search(listing.address.lower())
    ):
        return PlaceType.HAWKER

    # Google lists the main category first. The others are too loose: many restaurants add "Bar".
    main = categories[0] if categories else ""
    if is_bar(main):
        return PlaceType.BAR
    if words(main) & CAFE_WORDS:
        return PlaceType.CAFE
    return PlaceType.RESTAURANT


def is_bar(category: str) -> bool:
    """Whether this Google category is a place for alcoholic drinks."""
    return bool(words(category) & BAR_WORDS) and not words(category) & NOT_BAR_WORDS


def words(category: str) -> set[str]:
    return set(re.findall(r"[a-zé]+", category.lower()))
