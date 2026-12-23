"""`make dishes`: find which dishes the trial places' reviews mention, then print what to order
and what to skip at each place."""

import json
import sys
from collections.abc import Iterable, Mapping
from hashlib import sha256
from pathlib import Path

import yaml

from nettworth.ai import AIError, Ask, ask_all, connect
from nettworth.dish_reading import INSTRUCTIONS, read_dishes
from nettworth.dish_store import DishStore
from nettworth.dishes import Opinion, choose_dishes
from nettworth.raw import RAW, load_reviews
from nettworth.reviews import ReviewStore

ROOT = Path(__file__).parent.parent


def main() -> None:
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    model = yaml.safe_load((ROOT / "ai.yaml").read_text())["review_model"]
    database = ROOT / "data" / "nettworth.sqlite"
    try:
        find_dishes(
            {place["place_id"]: place["name"] for place in trial},
            connect(model),
            model,
            ReviewStore(database),
            DishStore(database),
            RAW,
        )
    except AIError as error:
        sys.exit(f"{error}\nPlaces already read are saved. Run `make dishes` again to carry on.")


def find_dishes(
    places: Mapping[str, str],
    ask: Ask,
    model: str,
    review_store: ReviewStore,
    dish_store: DishStore,
    raw: Path,
) -> None:
    """Read any new or changed reviews of `places` (ID to name), then print each one's dishes."""
    todo = unread(places, model, review_store, dish_store, raw)
    print(f"{len(todo)} AI call{'' if len(todo) == 1 else 's'}, one for each place.", flush=True)
    read_places(todo, ask, model, dish_store)

    print()
    found = 0
    for place_id, name in places.items():
        counted = review_store.counted(place_id)
        lists = choose_dishes(counted_opinions(place_id, review_store, dish_store).values())
        found += bool(lists.order or lists.skip)
        if review_store.reviews(place_id) and not review_store.labelled(place_id):
            result = "Unknown: run `make ratings` first"
        elif counted and dish_store.made_from(place_id) is None:
            result = "Unknown: its review text is deleted"
        else:
            named = [("Order this", lists.order), ("Maybe skip", lists.skip)]
            result = " | ".join(f"{title}: {', '.join(names)}" for title, names in named if names)
        print(f"{name} | {result or 'Not enough dish mentions'}")
    print(f"\n{found} of {len(places)} places have a dish to order or skip")
    not_again = [
        name
        for place_id, name in places.items()
        if dish_store.made_from(place_id) and _counted_text(place_id, review_store, raw) is None
    ]
    if not_again:
        print(f"Not read again, because some review text is deleted: {', '.join(not_again)}")


def unread(
    places: Iterable[str], model: str, review_store: ReviewStore, dish_store: DishStore, raw: Path
) -> dict[str, dict[str, str]]:
    """The places whose counted reviews are new or have changed: place ID to those reviews.

    A place is left out if some of its text is deleted, so what was read before is kept.
    """
    todo = {}
    for place_id in places:
        reviews = _counted_text(place_id, review_store, raw)
        if reviews and dish_store.made_from(place_id) != _made_from(reviews, model):
            todo[place_id] = reviews
    return todo


def read_places(
    todo: Mapping[str, Mapping[str, str]], ask: Ask, model: str, dish_store: DishStore
) -> None:
    """Read the reviews that `unread` gave, with one AI call a place, saving each answer."""

    def read(place_id: str) -> list[dict[str, Opinion]]:
        return read_dishes(list(todo[place_id].values()), ask)

    def save(place_id: str, opinions: list[dict[str, Opinion]]) -> None:
        by_review = dict(zip(todo[place_id], opinions, strict=True))
        dish_store.save(place_id, _made_from(todo[place_id], model), by_review)

    ask_all(list(todo), read, save)


def counted_opinions(
    place_id: str, review_store: ReviewStore, dish_store: DishStore
) -> dict[str, dict[str, Opinion]]:
    """Review ID to its opinions, for reviews that count now. Some may have stopped counting
    after they were read."""
    opinions = dish_store.opinions(place_id)
    return {review: opinions.get(review, {}) for review in review_store.counted(place_id)}


def _counted_text(place_id: str, review_store: ReviewStore, raw: Path) -> dict[str, str] | None:
    """Review ID to English text for each counted review, or None if any text is deleted."""
    texts = {review.review_id: review.english for review in load_reviews(raw, place_id)}
    counted = review_store.counted(place_id)
    if not all(review_id in texts for review_id in counted):
        return None
    return {review_id: texts[review_id] for review_id in counted}


def _made_from(reviews: Mapping[str, str], model: str) -> str:
    """Changes with the reviews, instructions or model, so any change means reading them again."""
    return sha256(f"{model}\n{INSTRUCTIONS}\n{json.dumps(reviews)}".encode()).hexdigest()


if __name__ == "__main__":
    main()
