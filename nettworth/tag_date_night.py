"""`make date-night`: decide from their reviews which trial places suit a date night. Uses no AI."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from nettworth.date_night import DateNight, decide_date_night, suggests_date_night
from nettworth.date_night_store import DateNightStore
from nettworth.listings import Listing
from nettworth.overrides import Overrides
from nettworth.place_type import PlaceType, place_type
from nettworth.raw import RAW, load_reviews
from nettworth.store import ListingStore

ROOT = Path(__file__).parent.parent


@dataclass(frozen=True)
class TaggedPlace:
    place_id: str
    name: str
    kind: PlaceType


def main() -> None:
    database = ROOT / "data" / "nettworth.sqlite"
    listings = {listing.place_id: listing for listing in ListingStore(database).all()}
    corrections = Overrides(ROOT / "overrides.yaml")
    places = [
        tagged_place(listings[trial["place_id"]], trial["hawker_centre"], corrections)
        for trial in yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    ]
    tag_places(places, DateNightStore(database), RAW, date.today())


def tagged_place(
    listing: Listing, hawker_centre: str | None, corrections: Overrides
) -> TaggedPlace:
    """With the corrected type, so that a place wrongly taken for a Hawker one is assessed."""
    corrected = corrections.changes(listing.place_id).get("place_type")
    kind = corrected or place_type(listing, hawker_centre)
    return TaggedPlace(listing.place_id, listing.name, kind)


def tag_places(
    places: Sequence[TaggedPlace], store: DateNightStore, raw: Path, today: date
) -> None:
    """Look for the words in any reviews still stored, then save and print each place's answer."""
    for place in places:
        if place.kind is PlaceType.HAWKER:
            answer, reviews = DateNight.NOT_ASSESSED, 0
        else:
            store.save_reviews(
                (review.review_id, place.place_id, review.date, suggests_date_night(review.english))
                for review in load_reviews(raw, place.place_id)
            )
            reviews = store.reviews_suggesting(place.place_id)
            answer = decide_date_night(reviews)
        store.save_answer(place.place_id, answer, reviews, today.isoformat())
        print(f"{answer:<12} | {reviews:>2} reviews suggest it | {place.name}")


if __name__ == "__main__":
    main()
