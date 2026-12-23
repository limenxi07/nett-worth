"""`make ratings`: label the trial places' reviews, then print Reviews+ for each place."""

import sys
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
from itertools import batched
from pathlib import Path

import yaml

from nettworth.ai import AIError, Ask, connect
from nettworth.labelling import INSTRUCTIONS, REVIEWS_PER_CALL, label_batch
from nettworth.raw import RAW, load_reviews
from nettworth.reviews import Review, ReviewStore
from nettworth.reviews_plus import FEWEST_FOR_A_RATING, Label, ReviewsPlus, calculate

ROOT = Path(__file__).parent.parent
CALLS_AT_ONCE = 8


def main() -> None:
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    model = yaml.safe_load((ROOT / "ai.yaml").read_text())["model"]
    try:
        rate(
            {place["place_id"]: place["name"] for place in trial},
            connect(model),
            model,
            ReviewStore(ROOT / "data" / "nettworth.sqlite"),
            RAW,
            date.today(),
        )
    except AIError as error:
        sys.exit(f"{error}\nLabels already made are saved. Run `make ratings` again to carry on.")


def rate(
    places: Mapping[str, str], ask: Ask, model: str, store: ReviewStore, raw: Path, today: date
) -> None:
    """Label any unlabelled reviews of `places` (ID to name), then print each one's Reviews+."""
    reviews = [review for place_id in places for review in load_reviews(raw, place_id)]
    _label(reviews, ask, model, store)

    print()
    results = {place_id: calculate(store.labelled(place_id), today) for place_id in places}
    for place_id, result in results.items():
        print(f"{_describe(result)} | {places[place_id]}")
    enough = sum(result.counted >= FEWEST_FOR_A_RATING for result in results.values())
    print(f"\n{enough} of {len(places)} places have {FEWEST_FOR_A_RATING} or more counted reviews")
    unlabelled = sum(
        len(store.reviews(place_id)) - len(store.labelled(place_id)) for place_id in places
    )
    if unlabelled:
        have = "review has" if unlabelled == 1 else "reviews have"
        print(f"{unlabelled} {have} no label, because the text is no longer in {raw}.")


def _label(reviews: list[Review], ask: Ask, model: str, store: ReviewStore) -> None:
    """Label the reviews that are new or have changed, saving each AI answer as it arrives."""
    done = store.labels_made_from()
    todo = [r for r in reviews if done.get(r.review_id) != _made_from(r, model)]
    blank = [r for r in todo if not r.english.strip()]
    store.save_labels((r.review_id, Label.BLANK, _made_from(r, model)) for r in blank)

    written = [r for r in todo if r.english.strip()]
    batches = list(batched(written, REVIEWS_PER_CALL))
    print(
        f"{len(batches)} AI calls to label {len(written)} reviews. "
        f"{len(reviews) - len(todo)} were already labelled and {len(blank)} are blank.",
        flush=True,
    )
    finished = 0
    with ThreadPoolExecutor(max_workers=CALLS_AT_ONCE) as pool:
        for group in batched(batches, CALLS_AT_ONCE):
            calls = [pool.submit(label_batch, [r.english for r in batch], ask) for batch in group]
            failure: AIError | None = None
            for batch, call in zip(group, calls, strict=True):
                try:
                    labels = call.result()
                except AIError as error:
                    failure = failure or error  # raised below, once other answers are saved
                    continue
                store.save_labels(
                    (r.review_id, label, _made_from(r, model))
                    for r, label in zip(batch, labels, strict=True)
                )
                finished += 1
            print(f"{finished} of {len(batches)} calls done", flush=True)
            if failure:
                raise failure


def _made_from(review: Review, model: str) -> str:
    """Changes with the review, instructions or model, so any change means labelling it again."""
    return sha256(f"{model}\n{INSTRUCTIONS}\n{review.english}".encode()).hexdigest()


def _describe(result: ReviewsPlus) -> str:
    rating = "Not enough data" if result.rating is None else f"{result.rating:.1f}"
    dates = f"{result.oldest} to {result.newest}" if result.counted else "no dates"
    left_out = ", ".join(
        f"{result.excluded.get(label, 0)} {label}"
        for label in (Label.BLANK, Label.LOW_DETAIL, Label.FREEBIE)
    )
    freebies = " | Freebies for reviews" if result.freebies_for_reviews else ""
    return f"{rating:<15} | {result.counted} counted, {dates} | {left_out}{freebies}"


if __name__ == "__main__":
    main()
