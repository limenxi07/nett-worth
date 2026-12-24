"""`make dishes`: find which dishes the trial places' reviews mention, then print what to order
and what to skip at each place."""

import json
import sys
from collections.abc import Iterable, Mapping
from hashlib import sha256
from pathlib import Path

import yaml

from nettworth.ai import AIError, Ask, ask_all, connect, latest_version
from nettworth.dish_names import INSTRUCTIONS as NAME_INSTRUCTIONS
from nettworth.dish_names import find_repeats
from nettworth.dish_reading import INSTRUCTIONS, read_dishes
from nettworth.dish_store import DishStore
from nettworth.dishes import DishLists, Opinion, choose_dishes, count_mentions, rename
from nettworth.raw import RAW, load_reviews
from nettworth.reviews import ReviewStore

ROOT = Path(__file__).parent.parent


def main() -> None:
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    models = yaml.safe_load((ROOT / "ai.yaml").read_text())
    database = ROOT / "data" / "nettworth.sqlite"
    try:
        reader = latest_version(models["review_model"])
        merger = latest_version(models["dish_name_model"])
        find_dishes(
            {place["place_id"]: place["name"] for place in trial},
            connect(reader),
            reader,
            connect(merger),
            merger,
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
    ask_names: Ask,
    names_model: str,
    review_store: ReviewStore,
    dish_store: DishStore,
    raw: Path,
) -> None:
    """Read any new or changed reviews of `places` (ID to name), join dishes that go by two names,
    then print each place's dishes."""
    todo = unread(places, model, review_store, dish_store, raw)
    print(f"{len(todo)} AI call{'' if len(todo) == 1 else 's'} to read reviews.", flush=True)
    read_places(todo, ask, model, review_store, dish_store)
    _join_repeats(places, ask_names, names_model, review_store, dish_store)

    print()
    found = 0
    for place_id, name in places.items():
        lists = place_dishes(place_id, review_store, dish_store)
        found += bool(lists and (lists.order or lists.skip))
        if review_store.reviews(place_id) and not review_store.labelled(place_id):
            result = "Unknown: run `make ratings` first"
        elif lists is None:
            result = "Unknown: its review text is deleted"
        else:
            named = [("Order this", lists.order), ("Maybe skip", lists.skip)]
            result = " | ".join(f"{title}: {', '.join(names)}" for title, names in named if names)
        print(f"{name} | {result or 'Not enough dish mentions'}")
    print(f"\n{found} of {len(places)} places have a dish to order or skip")
    for place_id, name in places.items():
        for repeat, chosen in dish_store.names(place_id).items():
            print(f"{name}: {repeat} is {chosen}")


def place_dishes(
    place_id: str, review_store: ReviewStore, dish_store: DishStore
) -> DishLists | None:
    """The place's dishes to order and to skip, or None if that is Unknown.

    Finding no dish means "Not enough dish mentions" only if every review that counts was read.
    """
    opinions = counted_opinions(place_id, review_store, dish_store)
    lists = choose_dishes(rename(opinions.values(), dish_store.names(place_id)))
    if not lists.order and not lists.skip and not opinions.keys() <= dish_store.read(place_id).keys():
        return None
    return lists


def _join_repeats(
    places: Iterable[str], ask: Ask, model: str, review_store: ReviewStore, dish_store: DishStore
) -> None:
    """Find names for the same dish, with one AI call for each place whose names have changed."""
    todo = {}
    for place_id in places:
        opinions = counted_opinions(place_id, review_store, dish_store).values()
        names = sorted(count_mentions(opinions))
        if dish_store.names_made_from(place_id) == _hash(model, NAME_INSTRUCTIONS, names):
            continue
        if len(names) > 1:
            todo[place_id] = names
        else:
            dish_store.save_names(place_id, _hash(model, NAME_INSTRUCTIONS, names), {})
    print(f"{len(todo)} AI call{'' if len(todo) == 1 else 's'} to find repeated names.", flush=True)

    def save(place_id: str, names: dict[str, str]) -> None:
        made_from = _hash(model, NAME_INSTRUCTIONS, todo[place_id])
        dish_store.save_names(place_id, made_from, names)

    ask_all(list(todo), lambda place_id: find_repeats(todo[place_id], ask), save)


def unread(
    places: Iterable[str], model: str, review_store: ReviewStore, dish_store: DishStore, raw: Path
) -> dict[str, dict[str, str]]:
    """The counted reviews that are new or have changed: place ID to review ID to English text.

    Reviews whose text is deleted are left out, so what was read in them before is kept.
    """
    todo = {}
    for place_id in places:
        texts = {review.review_id: review.english for review in load_reviews(raw, place_id)}
        done = dish_store.read(place_id)
        new = {
            review_id: texts[review_id]
            for review_id in review_store.counted(place_id)
            if review_id in texts and done.get(review_id) != _made_from(texts[review_id], model)
        }
        if new:
            todo[place_id] = new
    return todo


def read_places(
    todo: Mapping[str, Mapping[str, str]],
    ask: Ask,
    model: str,
    review_store: ReviewStore,
    dish_store: DishStore,
) -> None:
    """Read the reviews that `unread` gave, with one AI call a place, saving each answer."""
    known = {}
    for place_id, reviews in todo.items():
        opinions = counted_opinions(place_id, review_store, dish_store)
        kept = [said for review_id, said in opinions.items() if review_id not in reviews]
        known[place_id] = sorted(count_mentions(rename(kept, dish_store.names(place_id))))

    def read(place_id: str) -> list[dict[str, Opinion]]:
        return read_dishes(list(todo[place_id].values()), ask, known[place_id])

    def save(place_id: str, opinions: list[dict[str, Opinion]]) -> None:
        texts = todo[place_id]
        made_from = {review_id: _made_from(text, model) for review_id, text in texts.items()}
        dish_store.save(place_id, dict(zip(texts, opinions, strict=True)), made_from)

    ask_all(list(todo), read, save)


def counted_opinions(
    place_id: str, review_store: ReviewStore, dish_store: DishStore
) -> dict[str, dict[str, Opinion]]:
    """Review ID to its opinions, for reviews that count now. Some may have stopped counting
    after they were read."""
    opinions = dish_store.opinions(place_id)
    return {review: opinions.get(review, {}) for review in review_store.counted(place_id)}


def _made_from(review: str, model: str) -> str:
    """Changes with the review, instructions or model, so any change means reading it again."""
    return _hash(model, INSTRUCTIONS, review)


def _hash(model: str, instructions: str, asked: str | list[str]) -> str:
    return sha256(f"{model}\n{instructions}\n{json.dumps(asked)}".encode()).hexdigest()


if __name__ == "__main__":
    main()
