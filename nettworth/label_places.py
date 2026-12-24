"""`make labels`: label what reviews and photos say about each trial place, then decide aircon."""

import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import batched
from pathlib import Path

import yaml

from nettworth import aircon_photos, review_topics
from nettworth.ai import AI, AIError, ask_all, connect, connect_to_files, latest_version
from nettworth.aircon import Aircon, AirconAnswer, Evidence, decide_aircon
from nettworth.areas import Areas, load_areas, mall_of
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.raw import RAW, load_reviews
from nettworth.review_topics import REVIEWS_PER_CALL, Queue, Topics, Vouchers, read_topics
from nettworth.reviews import Review, ReviewStore
from nettworth.store import ListingStore

ROOT = Path(__file__).parent.parent


@dataclass(frozen=True)
class LabelledPlace:
    place_id: str
    name: str
    building: str | None  # the listed hawker centre or mall it is in, if any
    default: Aircon | None  # what is usual there


def main() -> None:
    name = yaml.safe_load((ROOT / "ai.yaml").read_text())["review_model"]
    areas = load_areas(ROOT / "areas.yaml")
    database = ROOT / "data" / "nettworth.sqlite"
    listings = {listing.place_id: listing for listing in ListingStore(database).all()}
    places = [
        labelled_place(listings[trial["place_id"]], trial["hawker_centre"], areas)
        for trial in yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    ]
    try:
        model = latest_version(name)
        label_places(
            places,
            AI(connect(model), connect_to_files(model)),
            model,
            ReviewStore(database),
            LabelStore(database),
            RAW,
            date.today(),
        )
    except AIError as error:
        sys.exit(f"{error}\nLabels already made are saved. Run `make labels` again to carry on.")


def labelled_place(listing: Listing, hawker_centre: str | None, areas: Areas) -> LabelledPlace:
    """The place with what is usual for the building it is in."""
    for centre in areas.hawker_centres:
        if centre.name == hawker_centre:
            return LabelledPlace(listing.place_id, listing.name, centre.name, centre.aircon)
    mall = mall_of(listing.address, listing.postal_code, areas.malls)
    return LabelledPlace(listing.place_id, listing.name, mall, Aircon.YES if mall else None)


def label_places(
    places: Sequence[LabelledPlace],
    ai: AI,
    model: str,
    review_store: ReviewStore,
    store: LabelStore,
    raw: Path,
    today: date,
) -> None:
    """Label anything new or changed, then decide, save and print each place's aircon."""
    reviews = {place.place_id: load_reviews(raw, place.place_id) for place in places}
    label_reviews([review for found in reviews.values() for review in found], ai, model, store)
    label_photos(reviews, ai, model, store, raw)

    print()
    answers = []
    topics: list[Topics] = []
    for place in places:
        said = store.topics(place.place_id)
        topics += said.values()
        shown = store.photo_aircon(place.place_id)
        # Dates come from the records, because labels outlast the raw files.
        review_dates = {row[0]: row[1] for row in review_store.reviews(place.place_id)}
        photo_dates = dict(review_store.photos(place.place_id))
        found = decide_aircon(
            [Evidence(review_dates[id_], topic.aircon) for id_, topic in said.items()],
            [Evidence(photo_dates[id_], aircon) for id_, aircon in shown.items()],
            place.default,
        )
        store.save_answer(place.place_id, found, today.isoformat())
        answers.append(found)
        print(_describe(place, found))
    known = sum(found.answer is not Aircon.UNKNOWN for found in answers)
    print(f"\n{known} of {len(places)} places have an aircon answer")
    print(_summary(topics))


def label_reviews(reviews: Sequence[Review], ai: AI, model: str, store: LabelStore) -> None:
    """Read the reviews that are new or have changed. Blank ones say nothing, so need no AI."""
    done = store.topics_made_from()

    def row(review: Review, topics: Topics) -> tuple[str, str, Topics, str]:
        made_from = review_topics.made_from(review.english, model)
        return review.review_id, review.place_id, topics, made_from

    todo = [r for r in reviews if done.get(r.review_id) != row(r, Topics())[3]]
    store.save_topics(row(r, Topics()) for r in todo if not r.english.strip())
    written = [r for r in todo if r.english.strip()]
    batches = list(batched(written, REVIEWS_PER_CALL))
    print(f"{len(batches)} AI calls to read {len(written)} reviews.", flush=True)
    ask_all(
        batches,
        lambda batch: read_topics([r.english for r in batch], ai.ask),
        lambda batch, found: store.save_topics(map(row, batch, found)),
    )


def label_photos(
    reviews: Mapping[str, Sequence[Review]], ai: AI, model: str, store: LabelStore, raw: Path
) -> None:
    """Judge the photos of these places (ID to reviews) that this model has not judged before."""
    made_from = aircon_photos.made_from(model)
    done = store.photos_judged(made_from)
    photos = {
        photo.photo_id: place_id
        for place_id, found in reviews.items()
        for review in found
        for photo in review.photos
        if _file(raw, photo.photo_id).exists() and photo.photo_id not in done
    }
    print(f"{len(photos)} AI calls to judge {len(photos)} photos.", flush=True)
    ask_all(
        list(photos),
        lambda photo_id: aircon_photos.read_aircon(_file(raw, photo_id), ai.ask_about_file),
        lambda photo_id, aircon: store.save_photo(photo_id, photos[photo_id], aircon, made_from),
    )


def _file(raw: Path, photo_id: str) -> Path:
    return raw / "photos" / f"{photo_id}.jpg"


def _describe(place: LabelledPlace, found: AirconAnswer) -> str:
    source = f" | in {place.building}" if place.building else ""
    evidence = f"{found.reviews} reviews, {found.photos} photos"
    return f"{found.answer:<7} | {evidence}{source} | {place.name}"


def _summary(topics: Sequence[Topics]) -> str:
    vouchers = sum(topic.vouchers is not Vouchers.UNKNOWN for topic in topics)
    queues = Counter(queue for topic in topics for queue in topic.queues)
    cuisines = Counter(cuisine for topic in topics for cuisine in topic.cuisines)
    categories = Counter(category for topic in topics for category in topic.categories)
    return "\n".join(
        [
            f"Reviews that mention CDC vouchers: {vouchers}",
            "Queues: " + ", ".join(f"{queue} {queues[queue]}" for queue in Queue),
            "Cuisines: " + ", ".join(f"{name} {count}" for name, count in cuisines.most_common()),
            "Categories: " + ", ".join(f"{name} {n}" for name, n in categories.most_common()),
        ]
    )


if __name__ == "__main__":
    main()
