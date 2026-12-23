"""`make date-night`: score photos of each trial place, then decide which suit a date night."""

import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from nettworth import date_night_photos
from nettworth.ai import AIError, AskAboutFile, ask_all, connect_to_files
from nettworth.date_night import DateNight, DateNightAnswer, decide_date_night
from nettworth.date_night_store import DateNightStore
from nettworth.place_type import PlaceType, place_type
from nettworth.raw import RAW, load_reviews
from nettworth.store import ListingStore

ROOT = Path(__file__).parent.parent


@dataclass(frozen=True)
class ScoredPlace:
    place_id: str
    name: str
    kind: PlaceType


def main() -> None:
    model = yaml.safe_load((ROOT / "ai.yaml").read_text())["review_model"]
    database = ROOT / "data" / "nettworth.sqlite"
    listings = {listing.place_id: listing for listing in ListingStore(database).all()}
    places = [
        ScoredPlace(
            trial["place_id"],
            trial["name"],
            place_type(listings[trial["place_id"]], trial["hawker_centre"]),
        )
        for trial in yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    ]
    try:
        score_places(
            places, connect_to_files(model), model, DateNightStore(database), RAW, date.today()
        )
    except AIError as error:
        sys.exit(f"{error}\nScores already made are saved. Run `make date-night` again to go on.")


def score_places(
    places: Sequence[ScoredPlace],
    ask: AskAboutFile,
    model: str,
    store: DateNightStore,
    raw: Path,
    today: date,
) -> None:
    """Score any new photos, then decide, save and print each place's answer."""
    made_from = date_night_photos.made_from(model)
    done = store.photos_scored(made_from)
    assessed = [place for place in places if place.kind is not PlaceType.HAWKER]
    photos = {
        photo.photo_id: place.place_id
        for place in assessed
        for review in load_reviews(raw, place.place_id)
        for photo in review.photos
        if _file(raw, photo.photo_id).exists() and photo.photo_id not in done
    }
    print(f"{len(photos)} AI calls to score {len(photos)} photos.", flush=True)
    ask_all(
        list(photos),
        lambda photo_id: date_night_photos.read_photo(_file(raw, photo_id), ask),
        lambda photo_id, score: store.save_photo(photo_id, photos[photo_id], score, made_from),
    )

    print()
    for place in places:
        found = DateNightAnswer(DateNight.NOT_ASSESSED, None, 0)  # what a Hawker place gets
        if place in assessed:
            scores = store.photo_scores(place.place_id, made_from).values()
            found = decide_date_night([score for score in scores if score])
        store.save_answer(place.place_id, found, today.isoformat())
        points = "   -" if found.score is None else f"{found.score:.2f}"
        print(f"{found.answer:<12} | {points} | {found.photos:>2} photos | {place.name}")


def _file(raw: Path, photo_id: str) -> Path:
    return raw / "photos" / f"{photo_id}.jpg"


if __name__ == "__main__":
    main()
