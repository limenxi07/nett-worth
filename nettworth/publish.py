"""`make places`: write the file the app reads, from what is stored in SQLite. Uses no AI."""

import json
import re
import sys
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import yaml

from nettworth.categories import find_categories
from nettworth.cuisine_review import CuisineReview
from nettworth.cuisines import CuisineRules, find_cuisines, load_cuisine_rules
from nettworth.dish_store import DishStore
from nettworth.find_dishes import place_dishes
from nettworth.hours import opening_hours
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import Dish, Menu, Rates, load_rates
from nettworth.overrides import Overrides, correct_menu, correct_row
from nettworth.place_type import place_type
from nettworth.reviews import ReviewStore
from nettworth.reviews_plus import calculate
from nettworth.spend import Source, Spend
from nettworth.stall_numbers import StallNumberStore
from nettworth.store import ListingStore
from nettworth.unknowns import unknowns

ROOT = Path(__file__).parent.parent
CUISINE_REVIEW = ROOT / "cuisine_review.yaml"
OVERRIDES = ROOT / "overrides.yaml"
OUTPUT = ROOT / "app" / "public" / "data" / "places.json"
UNIT_NUMBER = re.compile(
    r"\bstall #?\d+( & \d+)*"  # "Stall 5 & 6"
    r"|#\w+ ?- ?\w+( ?[-/] ?\w+)*( & #?\w+-\w+)*"  # "#01-10/11", "#B1 - 03", "#01-05 & #K1-04"
    r"|#\d\d \d\d\b"  # "#01 26"
    # Without a "#", only a floor such as 01 or B2, because "42-44 Boat Quay" is a street number.
    r"|\b(0\d|B\d)-\d+\w?([-/]\w+)*",
    re.I,
)


def main() -> None:
    database = ROOT / "data" / "nettworth.sqlite"
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    places, hidden = ListingStore(database).published()
    hidden = Overrides(OVERRIDES).hidden(places, hidden)
    publish(
        {one: centre for one, centre in places.items() if one not in hidden}
        or {place["place_id"]: place["hawker_centre"] for place in trial},
        database,
        load_cuisine_rules(ROOT / "cuisines.yaml"),
        load_rates(ROOT / "charges.yaml"),
        CUISINE_REVIEW,
        OVERRIDES,
        OUTPUT,
        date.today(),
    )


def publish(
    places: Mapping[str, str | None],
    database: Path,
    rules: CuisineRules,
    rates: Rates,
    cuisine_review: Path,
    overrides: Path,
    output: Path,
    today: date,
) -> None:
    """Write every open place in `places` (ID to hawker centre, if any) to `output`.

    Every field written here must be marked Shown in `public_fields.py`, or the app will not build.
    """
    listings = {listing.place_id: listing for listing in ListingStore(database).all()}
    missing = [one for one in places if one not in listings or not listings[one].collected]
    if missing:
        sys.exit(f"No dated listing is stored for {', '.join(missing)}. Run `make listings` first.")

    reviews, labels, menus = ReviewStore(database), LabelStore(database), MenuStore(database)
    dishes, signs = DishStore(database), StallNumberStore(database)
    rows: list[dict[str, Any]] = []
    new_cuisines: list[str] = []
    by_owner = CuisineReview(cuisine_review)
    corrections = Overrides(overrides)
    corrections.check(
        lambda one: one in listings or bool(reviews.reviews(one)), by_owner.answers.keys()
    )
    no_effect = []  # corrections that changed nothing, to tell the owner
    waiting = []  # places whose cuisine the owner is asked for
    for place_id, hawker_centre in places.items():
        listing = listings[place_id]
        if listing.closed or corrections.hides(place_id):
            continue
        changes = corrections.changes(place_id)
        its_type = changes.get("place_type") or place_type(listing, hawker_centre)
        topics = labels.topics(place_id)
        counted = [topics[one] for one in reviews.counted(place_id) if one in topics]
        saved, ignored = correct_menu(
            menus.menu(place_id), changes, its_type, listing.price_level, rates
        )
        menu_updated = _menu_updated(saved, reviews.collected(place_id)) if saved else ""
        cuisines = find_cuisines(
            listing.categories,
            [one.cuisines for one in counted],
            rules,
            listing.name,
            menus.cuisines(place_id),
        )
        typed = changes.get("cuisines", by_owner.answers.get(place_id))
        if typed is not None:
            cuisines = find_cuisines((), (), rules, menu=typed)  # to merge spellings, add parents
        elif not cuisines.labels:
            waiting.append((place_id, listing.name, _maps_link(listing)))
        new_cuisines += [f"{label} ({listing.name})" for label in cuisines.new]
        address = changes.get("address") or _address(listing)
        rows.append(
            {
                "id": place_id,
                "name": listing.name,
                "place_type": its_type,
                "cuisines": cuisines.labels or None,  # None means "Unknown"
                "categories": find_categories(
                    listing.categories,
                    [one.categories for one in counted],
                    saved.menu.dishes if saved and saved.menu else (),
                ),
                "address": address,
                "unit_number": unit_in(address) or signs.number(place_id),
                "lat": round(listing.lat, 6),
                "lon": round(listing.lon, 6),
                "google_maps": _maps_link(listing),
                "hours": opening_hours(listing.hours),  # None means "Unknown"
                # The oldest source of this group. Labels from reviews and menus are newer.
                "basics_updated": listing.collected,
                "reviews_plus": _reviews_plus(place_id, reviews, dishes, today),
                # None means the menu was never looked for ("Unknown"), not "No menu found".
                "menu": _menu(saved.menu, menu_updated) if saved else None,
                "spend": _spend(saved.spend, menu_updated, listing) if saved else None,
            }
        )
        ignored += correct_row(rows[-1], changes)
        no_effect += [f"{listing.name}: {field}" for field in ignored]

    output.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(json.dumps(row, ensure_ascii=False) for row in rows)  # one place a line
    output.write_text(f'{{"places": [\n{lines}\n]}}\n', encoding="utf-8")
    print(f"{len(rows)} places written to {output}")
    by_owner.save(waiting)
    if waiting:
        count = "1 place has" if len(waiting) == 1 else f"{len(waiting)} places have"
        names = ", ".join(name for _, name, _ in waiting)
        print(f"{count} no cuisine: {names}. Add it in {cuisine_review.name}.")
    print(f"Hours unknown: {sum(row['hours'] is None for row in rows)}")
    # If either is not 0, some results are older than the date shown with them.
    ids = [(row["id"], row["name"]) for row in rows]
    no_label = [(name, len(reviews.reviews(one)) - len(reviews.labelled(one))) for one, name in ids]
    print(f"Reviews with no label: {_total(no_label)}. `make ratings` labels the trial places'.")
    unread = [(name, len(set(reviews.counted(one)) - dishes.read(one).keys())) for one, name in ids]
    print(f"Counted reviews not read for dishes: {_total(unread)}. `make dishes` reads the trial places'.")
    if new_cuisines:
        print("New cuisine labels to check and add to cuisines.yaml:", *new_cuisines, sep="\n  ")
    print("\n".join(unknowns(rows)))
    shown = [one for one, _ in ids]
    no_effect += [f"{one} is not in the app" for one in corrections.not_shown(shown)]
    if no_effect:
        print(f"NEEDS ATTENTION: these corrections in {overrides.name} have no effect:")
        print("\n".join(f"  {one}" for one in no_effect))


def _total(counts: list[tuple[str, int]]) -> str:
    """The total and the places it comes from, such as "3 (Fortuna, Tian Tian)"."""
    where = ", ".join(name for name, count in counts if count)
    return f"{sum(count for _, count in counts)}{f' ({where})' if where else ''}"


def _reviews_plus(
    place_id: str, reviews: ReviewStore, dishes: DishStore, today: date
) -> dict[str, Any] | None:
    """The rating and dish names, or None ("Unknown") if no reviews were collected and labelled.

    Why reviews were left out, and how often a dish is mentioned, are Internal: never add them.
    """
    collected, labelled = reviews.collected(place_id), reviews.labelled(place_id)
    if not collected or not labelled:
        return None
    result = calculate(labelled, today)
    lists = place_dishes(place_id, reviews, dishes)
    return {
        "rating": result.rating,  # None means "Not enough data"
        "counted": result.counted,
        "oldest": result.oldest,
        "newest": result.newest,
        "freebies_for_reviews": result.freebies_for_reviews,
        # None means "Unknown". The app shows nothing for an empty list.
        "order_this": lists.order if lists else None,
        "maybe_skip": lists.skip if lists else None,
        "updated": collected,
    }


def _menu(menu: Menu | None, updated: str) -> dict[str, Any]:
    """The nett menu. No dishes means "No menu found".

    Printed prices, and prices without charges, are Internal: never add them.
    """
    if not menu:
        nothing = dict.fromkeys(("charges", "photo_posted", "website"))
        return {"dishes": [], **nothing, "promotions": [], "updated": updated}
    return {
        "dishes": [{**_priced(dish), "type": dish.type} for dish in menu.dishes],
        "charges": menu.charges,
        "photo_posted": menu.photo_posted,
        "website": menu.website,
        "promotions": [
            {**_priced(one.dish), "month": one.posted[:7] if one.posted else None}  # "2026-11"
            for one in menu.promotions
        ],
        "updated": updated,
    }


def _spend(spend: Spend | None, menu_updated: str, listing: Listing) -> dict[str, Any]:
    """Typical spend. No band means "Unknown". The exact figure is Internal: never add it."""
    if not spend:
        nothing = {"band": None, "estimated": False, "source": None, "may_have_changed": False}
        return {**nothing, "updated": menu_updated}
    return {
        "band": spend.band,
        "estimated": spend.estimated,
        "source": spend.source,
        "may_have_changed": spend.may_have_changed,
        "updated": listing.collected if spend.source is Source.GOOGLE else menu_updated,
    }


def _priced(dish: Dish) -> dict[str, Any]:
    return {
        "name": dish.name,
        "description": dish.description,
        "nett_price": float(dish.nett),
        "estimated": dish.nett_without_charges is not None,
    }


def _menu_updated(saved: PlaceMenu, collected: str | None) -> str:
    """How old the menu's source is.

    Website pages have their own date. Photos come with the reviews, so reading them again does not
    make them newer. If reviews were collected since, their photos are not in this menu yet.
    """
    if (saved.menu and saved.menu.website) or not collected:
        return saved.updated
    return min(collected, saved.updated)


def unit_in(address: str) -> str | None:
    """The unit or stall number in this address."""
    unit = UNIT_NUMBER.search(address)
    return unit[0] if unit else None


def _address(listing: Listing) -> str:
    """Google puts the place's name inside its address: "7 Craig Rd, Fortuna, Singapore 089667"."""
    without_name = re.sub(rf" {re.escape(listing.name)}(?=,|$)", "", listing.address)
    if UNIT_NUMBER.search(listing.address) and not UNIT_NUMBER.search(without_name):
        return listing.address  # the unit number is part of the name
    return re.sub(r",\s*(?=,|$)", "", without_name)


def _maps_link(listing: Listing) -> str:
    """A link in the form Google documents, because scraped ones are long and vary in form."""
    query = {"api": 1, "query": listing.name, "query_place_id": listing.place_id}
    return f"https://www.google.com/maps/search/?{urlencode(query)}"


if __name__ == "__main__":
    main()
