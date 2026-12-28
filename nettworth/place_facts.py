"""Facts about a place that both the app's data file and the review screen need."""

import re
from urllib.parse import urlencode

from nettworth.aircon import Evidence
from nettworth.cuisines import CuisineRules, Cuisines, find_cuisines
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.review_topics import Topics
from nettworth.reviews import ReviewStore

UNIT_NUMBER = re.compile(
    r"\bstall #?\d+( & \d+)*"  # "Stall 5 & 6"
    r"|#\w+ ?- ?\w+( ?[-/] ?\w+)*( & #?\w+-\w+)*"  # "#01-10/11", "#B1 - 03", "#01-05 & #K1-04"
    r"|#\d\d \d\d\b"  # "#01 26"
    # Without a "#", only a floor such as 01 or B2, because "42-44 Boat Quay" is a street number.
    r"|\b(0\d|B\d)-\d+\w?([-/]\w+)*",
    re.I,
)


def unit_in(address: str) -> str | None:
    """The unit or stall number in this address."""
    unit = UNIT_NUMBER.search(address)
    return unit[0] if unit else None


def tidy_address(listing: Listing) -> str:
    """Google puts the place's name inside its address: "7 Craig Rd, Fortuna, Singapore 089667"."""
    without_name = re.sub(rf" {re.escape(listing.name)}(?=,|$)", "", listing.address)
    if UNIT_NUMBER.search(listing.address) and not UNIT_NUMBER.search(without_name):
        return listing.address  # the unit number is part of the name
    return re.sub(r",\s*(?=,|$)", "", without_name)


def postal_code_in(address: str) -> str | None:
    """The postal code at the end of this address, where Google and the owner write it."""
    found = re.findall(r"\b\d{6}\b", address)
    return found[-1] if found else None


def with_postal_code(listing: Listing, postal_code: str) -> str:
    """The place's address with this postal code, whether or not Google gives another."""
    address = tidy_address(listing)
    if listing.postal_code and listing.postal_code in address:
        return address.replace(listing.postal_code, postal_code)
    return f"{re.sub(r',? *Singapore$', '', address)}, Singapore {postal_code}"


def maps_link(listing: Listing) -> str:
    """A link in the form Google documents, because scraped ones are long and vary in form."""
    query = {"api": 1, "query": listing.name, "query_place_id": listing.place_id}
    return f"https://www.google.com/maps/search/?{urlencode(query)}"


def menu_updated(saved: PlaceMenu, collected: str | None) -> str:
    """How old the menu's source is.

    Website pages have their own date. Photos come with the reviews, so reading them again does not
    make them newer. If reviews were collected since, their photos are not in this menu yet.
    """
    if (saved.menu and saved.menu.website) or not collected:
        return saved.updated
    return min(collected, saved.updated)


def counted_topics(place_id: str, reviews: ReviewStore, labels: LabelStore) -> list[Topics]:
    """What each counted review says, if it was read."""
    topics = labels.topics(place_id)
    return [topics[one] for one in reviews.counted(place_id) if one in topics]


def aircon_evidence(
    place_id: str, reviews: ReviewStore, labels: LabelStore
) -> tuple[list[Evidence], list[Evidence]]:
    """What each review and each photo says about aircon.

    Dates come from the records, because labels outlast the raw files.
    """
    said, shown = labels.topics(place_id), labels.photo_aircon(place_id)
    return (
        [Evidence(row[1], said[row[0]].aircon) for row in reviews.reviews(place_id) if row[0] in said],
        [Evidence(day, shown[one]) for one, day in reviews.photos(place_id) if one in shown],
    )


def found_cuisines(
    listing: Listing,
    reviews: ReviewStore,
    labels: LabelStore,
    menus: MenuStore,
    rules: CuisineRules,
) -> Cuisines:
    """What the app finds by itself, whatever the owner has answered."""
    place_id = listing.place_id
    return find_cuisines(
        listing.categories,
        [one.cuisines for one in counted_topics(place_id, reviews, labels)],
        rules,
        listing.name,
        menus.cuisines(place_id),
    )
