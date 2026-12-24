"""Decides which reviews a refresh fetches, and fetches them without paying twice (spec 6.2).

- A place never fetched before: its newest 60.
- Any other place: only reviews posted since last time.
- A place with fewer than 50 counted reviews: its newest 100, while Apify credit is left over.
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date, timedelta
from math import ceil
from pathlib import Path
from typing import Protocol

from nettworth.apify import ESTIMATED_USD_PER_REVIEW, RunFailed
from nettworth.collect_reviews import REVIEWS_PER_PLACE, OverBudget, save_fetched
from nettworth.listings import Listing
from nettworth.refresh_run import Batch, Run, save_run
from nettworth.reviews import Fetched, ReviewStore
from nettworth.reviews_plus import NEWEST_USED

MOST_REVIEWS = 100  # a place, in a top-up or since last time
SURELY_SOME = 5  # a place expected to have this many new reviews has some, unless the scrape failed
SUSPICIOUS = 20  # if this many places have no review between them, something is wrong


class ReviewSource(Protocol):
    """What a refresh needs from Apify, so another scraper can take its place."""

    def spent_this_month_usd(self) -> float: ...

    def start(
        self, place_ids: Sequence[str], per_place: int, max_usd: float, since: str | None = None
    ) -> str: ...

    def finish(self, run_id: str) -> Fetched: ...


def plan_batches(
    listings: Sequence[Listing], store: ReviewStore, left_usd: float, today: date
) -> list[Batch]:
    """What to fetch for these places."""
    expected: dict[str, int] = {}
    since: dict[str, str] = {}
    new = []
    for listing in listings:
        place_id = listing.place_id
        collected = store.collected(place_id)
        if collected is None:
            new.append(place_id)
            expected[place_id] = min(REVIEWS_PER_PLACE, listing.review_count)
        else:
            # A day early, because Apify counts days in UTC. Reviews seen before are recognised.
            day_before = date.fromisoformat(collected) - timedelta(days=1)
            since[place_id] = day_before.isoformat()
            expected[place_id] = _expected_since(day_before, store, place_id, today)

    left = left_usd - _usd(sum(expected.values()))
    counted = {place_id: len(store.counted(place_id)) for place_id in since}
    top_up = []
    for listing in sorted(listings, key=lambda one: counted.get(one.place_id, NEWEST_USED)):
        place_id = listing.place_id
        most = min(MOST_REVIEWS, listing.review_count)
        extra = _usd(most - expected[place_id])
        if (
            counted.get(place_id, NEWEST_USED) < NEWEST_USED
            and len(store.reviews(place_id)) < most  # or there is nothing more to find
            and extra <= left
        ):
            left -= extra
            expected[place_id] = most
            top_up.append(place_id)

    batches = [Batch(new, REVIEWS_PER_PLACE, None), Batch(top_up, MOST_REVIEWS, None)]
    for day in sorted(set(since.values())):
        places = [one for one, date_ in since.items() if date_ == day and one not in top_up]
        batches.append(Batch(places, MOST_REVIEWS, day))
    for batch in batches:
        batch.expected = {place_id: expected[place_id] for place_id in batch.places}
    return [batch for batch in batches if batch.places]


def _expected_since(day: date, store: ReviewStore, place_id: str, today: date) -> int:
    """How many reviews to expect, from how quickly the stored ones were posted."""
    dates = [date.fromisoformat(posted) for _, posted, _, _ in store.reviews(place_id)]
    if not dates:
        return MOST_REVIEWS
    a_day = len(dates) / ((max(dates) - min(dates)).days + 1)
    return min(MOST_REVIEWS, ceil(a_day * (today - day).days))


def cost_usd(batches: Sequence[Batch]) -> float:
    """The estimate for the batches that are not paid for yet."""
    return _usd(sum(sum(batch.expected.values()) for batch in batches if not batch.run_id))


def _usd(reviews: int) -> float:
    return reviews * ESTIMATED_USD_PER_REVIEW


def collect_batches(
    run: Run,
    names: Mapping[str, str],
    source: ReviewSource,
    download: Callable[[str], bytes | None],
    store: ReviewStore,
    raw: Path,
    limit_usd: float,
) -> None:
    """Fetch every batch not saved yet. Each paid run's ID is kept as soon as it starts, so a run
    that is interrupted is read again instead of being paid for again.

    The places' collection dates do not change here. `save_dates` does that once everything is
    labelled, or reviews of a run that is given up would never be asked for again.
    """
    for batch in run.batches or []:
        if batch.saved:
            continue
        if not batch.run_id:
            left = limit_usd - source.spent_this_month_usd()
            if left <= 0:
                raise OverBudget("The monthly Apify limit in limits.yaml is used up.")
            batch.run_id = source.start(batch.places, batch.per_place, left, batch.since)
            save_run(raw, run)
        try:
            fetched = source.finish(batch.run_id)
            # A few places with none are only listed as failed, or one could stop every refresh.
            if not fetched.reviews and len(batch.places) >= SUSPICIOUS:
                raise RunFailed("Apify found no reviews. Google may be blocking it.")
        except RunFailed:
            batch.run_id = None  # reading it again would not help, so start another next time
            save_run(raw, run)
            raise
        places = {place_id: names[place_id] for place_id in batch.places}
        empty = save_fetched(places, fetched.reviews, download, store, raw)
        # A quiet place may have no new review. The newest reviews of a place are never none.
        batch.failed = [
            one for one in empty if not batch.since or batch.expected[one] >= SURELY_SOME
        ]
        batch.saved = True
        save_run(raw, run)
        print(f"{len(fetched.reviews)} reviews for US${fetched.cost_usd:.3f}", flush=True)


def save_dates(run: Run, store: ReviewStore) -> None:
    """Remember that these places are up to date, except any whose reviews did not come."""
    # The day the run started, because reviews posted since then may be missing.
    collected = date.fromisoformat(run.started)
    for batch in run.batches or []:
        for place_id in batch.places:
            if place_id not in batch.failed:
                store.save_collected(place_id, collected)
