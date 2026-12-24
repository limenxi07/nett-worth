"""`make reviews`: collect the newest reviews and photos of the 20 trial places."""

import os
import sys
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Protocol

import yaml

from nettworth.apify import ESTIMATED_USD_PER_REVIEW, Apify, ApifyError, connect, download_photo
from nettworth.raw import RAW, save_reviews
from nettworth.reviews import Fetched, Photo, Review, ReviewStore

ROOT = Path(__file__).parent.parent
REVIEWS_PER_PLACE = 60
PHOTOS_PER_PLACE = 15


class OverBudget(Exception):
    pass


class ReviewSource(Protocol):
    """What this command needs from Apify, so another scraper can take its place."""

    def spent_this_month_usd(self) -> float: ...

    def newest_reviews(
        self, place_ids: Sequence[str], per_place: int, max_usd: float
    ) -> Fetched: ...


def main() -> None:
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        sys.exit("Add APIFY_TOKEN to .env first.")
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    limit = yaml.safe_load((ROOT / "limits.yaml").read_text())["apify_usd_per_month"]
    try:
        collect_reviews(
            {place["place_id"]: place["name"] for place in trial},
            Apify(connect(token)),
            download_photo,
            ReviewStore(ROOT / "data" / "nettworth.sqlite"),
            RAW,
            limit,
            date.today(),
        )
    except (ApifyError, OverBudget) as error:
        sys.exit(str(error))


def collect_reviews(
    places: Mapping[str, str],
    source: ReviewSource,
    download: Callable[[str], bytes | None],
    store: ReviewStore,
    raw: Path,
    limit_usd: float,
    today: date,
) -> None:
    """Fetch reviews for `places` (ID to name). Records go to SQLite, text and photos to `raw`."""
    left = _check_budget(len(places) * REVIEWS_PER_PLACE, source.spent_this_month_usd(), limit_usd)
    fetched = source.newest_reviews(list(places), REVIEWS_PER_PLACE, left)
    empty = save_fetched(places, fetched.reviews, download, store, raw)
    for place_id in places.keys() - empty.keys():
        store.save_collected(place_id, today)
    if empty:  # every place chosen has at least 20 reviews, so none coming back is a fault
        names = ", ".join(empty.values())
        print(f"\nNo reviews came back for: {names}. Google may be blocking the scraper.")
    count = len(fetched.reviews)
    print(
        f"\n{count} reviews for US${fetched.cost_usd:.3f}, "
        f"or US${fetched.cost_usd / count * 1000:.2f} per 1,000 reviews"
    )


def save_fetched(
    places: Mapping[str, str],
    fetched: Sequence[Review],
    download: Callable[[str], bytes | None],
    store: ReviewStore,
    raw: Path,
) -> dict[str, str]:
    """Save these reviews and the newest photos in them. Returns the places that had no review."""
    by_place: dict[str, list[Review]] = {place_id: [] for place_id in places}
    for review in fetched:
        if review.place_id in by_place:
            by_place[review.place_id].append(review)
    for place_id, reviews in by_place.items():  # before photos, so a crash loses nothing paid for
        if reviews:
            save_reviews(reviews, raw, place_id)
            store.save_reviews(reviews)

    print()
    for place_id, reviews in by_place.items():
        photos = [photo for review in reviews for photo in review.photos]
        photos.sort(key=lambda photo: photo.date or "", reverse=True)  # undated ones last
        wanted = photos[:PHOTOS_PER_PLACE]
        saved = _save_photos(wanted, download, raw / "photos")
        store.save_photos(place_id, saved)
        with_text = sum(bool(review.text) for review in reviews)
        print(
            f"{len(reviews):>3} reviews ({with_text} with text), "
            f"{len(saved)} of {len(wanted)} photos | {places[place_id]}"
        )
    left_out = len(fetched) - sum(map(len, by_place.values()))
    if left_out:
        print(f"\n{left_out} review{'s' * (left_out > 1)} left out: from places not asked for.")
    return {place_id: places[place_id] for place_id, reviews in by_place.items() if not reviews}


def _check_budget(reviews: int, spent: float, limit: float) -> float:
    """Print the estimate and return what is left this month, or stop if that is not enough."""
    estimate = reviews * ESTIMATED_USD_PER_REVIEW
    print(f"Estimated cost: US${estimate:.3f} for up to {reviews} reviews")
    print(f"Spent on Apify this month: US${spent:.3f} of US${limit:.2f}", flush=True)
    if spent + estimate > limit:
        raise OverBudget("That is over the monthly limit in limits.yaml, so nothing was fetched.")
    return limit - spent


def _save_photos(
    photos: list[Photo], download: Callable[[str], bytes | None], folder: Path
) -> list[Photo]:
    """Download photos, eight at a time. Returns the ones that worked."""
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        images = list(pool.map(download, [photo.link for photo in photos]))
    saved = []
    for photo, image in zip(photos, images, strict=True):
        if image:
            (folder / f"{photo.photo_id}.jpg").write_bytes(image)
            saved.append(photo)
    return saved


if __name__ == "__main__":
    main()
