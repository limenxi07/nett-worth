"""`make places`: write the file the app reads, from what is stored in SQLite. Uses no AI."""

import json
import sys
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from nettworth.aircon import Aircon, AirconSource, decide_aircon
from nettworth.categories import find_categories
from nettworth.cdc_vouchers import Answer, decide_vouchers, on_list
from nettworth.corrections import correct_menu, correct_row
from nettworth.cuisines import CuisineRules, find_cuisines, load_cuisine_rules
from nettworth.date_night import DateNight
from nettworth.date_night_store import DateNightStore
from nettworth.dish_store import DishStore
from nettworth.find_dishes import place_dishes
from nettworth.hours import opening_hours
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.menu_store import MenuStore
from nettworth.menus import Dish, Menu, Rates, load_rates
from nettworth.merchant_list import MerchantStore
from nettworth.overrides import Overrides
from nettworth.peak_times import busiest_days, queue_mealtimes
from nettworth.place_facts import (
    aircon_evidence,
    counted_topics,
    found_cuisines,
    maps_link,
    menu_updated,
    postal_code_in,
    tidy_address,
    unit_in,
)
from nettworth.place_type import PlaceType, place_type
from nettworth.reviews import ReviewStore
from nettworth.reviews_plus import calculate
from nettworth.spend import Source, Spend
from nettworth.stall_numbers import StallNumberStore
from nettworth.station_walks import StationWalkStore, location
from nettworth.store import ListingStore
from nettworth.unknowns import unknowns

ROOT = Path(__file__).parent.parent
OVERRIDES = ROOT / "overrides.yaml"
OUTPUT = ROOT / "app" / "public" / "data" / "places.json"


def main() -> None:
    publish_current(
        ROOT / "data" / "nettworth.sqlite",
        load_trial(ROOT / "trial_places.yaml"),
        load_cuisine_rules(ROOT / "cuisines.yaml"),
        load_rates(ROOT / "charges.yaml"),
        OVERRIDES,
        OUTPUT,
        date.today(),
    )


def load_trial(file: Path) -> dict[str, str | None]:
    """The trial places: ID to hawker centre, if any."""
    return {one["place_id"]: one["hawker_centre"] for one in yaml.safe_load(file.read_text())}


def publish_current(
    database: Path,
    trial: Mapping[str, str | None],
    rules: CuisineRules,
    rates: Rates,
    overrides: Path,
    output: Path,
    today: date,
) -> None:
    """Publish the places of the last refresh, or the trial places if there has been none."""
    places, hidden = ListingStore(database).published()
    hidden = Overrides(overrides).hidden(places, hidden)
    shown = {one: centre for one, centre in places.items() if one not in hidden}
    publish(shown or trial, database, rules, rates, overrides, output, today)


def publish(
    places: Mapping[str, str | None],
    database: Path,
    rules: CuisineRules,
    rates: Rates,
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
    walks, merchants = StationWalkStore(database), MerchantStore(database)
    nights = DateNightStore(database)
    rows: list[dict[str, Any]] = []
    new_cuisines: list[str] = []
    corrections = Overrides(overrides)
    corrections.check(listings.keys(), reviews)
    no_effect = []  # corrections that changed nothing, to tell the owner
    no_cuisine = []
    for place_id, hawker_centre in places.items():
        listing = listings[place_id]
        if listing.closed or corrections.hides(place_id):
            continue
        changes = corrections.changes(place_id)
        its_type = changes.get("place_type") or place_type(listing, hawker_centre)
        saved, ignored = correct_menu(
            menus.menu(place_id), changes, its_type, listing.price_level, rates
        )
        updated = menu_updated(saved, reviews.collected(place_id)) if saved else ""
        if "cuisines" in changes:  # to merge spellings and add parents
            cuisines = find_cuisines((), (), rules, menu=changes["cuisines"])
        else:
            cuisines = found_cuisines(listing, reviews, labels, menus, rules)
            no_cuisine += [] if cuisines.labels else [listing.name]
        new_cuisines += [f"{label} ({listing.name})" for label in cuisines.new]
        lat, lon = location(listing, changes)
        address = changes.get("address") or tidy_address(listing)
        unit_number = unit_in(address) or signs.number(place_id)
        postal_code = postal_code_in(address) or listing.postal_code
        is_on_list = on_list(
            changes.get("name", listing.name),
            postal_code,
            changes.get("unit_number", unit_number),
            hawker_centre,
            merchants.at(postal_code),
        )
        rows.append(
            {
                "id": place_id,
                "name": listing.name,
                "place_type": its_type,
                "cuisines": cuisines.labels or None,  # None means "Unknown"
                "categories": find_categories(
                    listing.categories,
                    [one.categories for one in counted_topics(place_id, reviews, labels)],
                    saved.menu.dishes if saved and saved.menu else (),
                ),
                "date_night": _date_night(place_id, its_type, nights),
                "address": address,
                "unit_number": unit_number,
                "lat": lat,
                "lon": lon,
                "google_maps": maps_link(listing),
                # None means OneMap has not timed the walks, so the app shows a rough estimate.
                "nearest_stations": walks.nearest((lat, lon)),
                "hours": opening_hours(listing.hours),  # None means "Unknown"
                # The oldest source of this group. Labels from reviews and menus are newer.
                "basics_updated": listing.collected,
                "reviews_plus": _reviews_plus(place_id, reviews, dishes, today),
                # None means the menu was never looked for ("Unknown"), not "No menu found".
                "menu": _menu(saved.menu, updated) if saved else None,
                "spend": _spend(saved.spend, updated, listing) if saved else None,
                # None means nobody has worked it out. The app shows "Unknown" for that too.
                "aircon": _aircon(place_id, hawker_centre, reviews, labels, changes),
                # None means the official list was never fetched ("Unknown").
                "cdc_vouchers": _vouchers(
                    place_id, is_on_list, merchants.checked(), reviews, labels, changes, today
                ),
                "peak_times": _peak_times(listing, reviews, labels, changes),
            }
        )
        ignored += correct_row(rows[-1], changes)
        no_effect += [f"{listing.name}: {field}" for field in ignored]

    output.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(json.dumps(row, ensure_ascii=False) for row in rows)  # one place a line
    output.write_text(f'{{"places": [\n{lines}\n]}}\n', encoding="utf-8")
    print(f"{len(rows)} places written to {output}")
    if no_cuisine:
        count = "1 place has" if len(no_cuisine) == 1 else f"{len(no_cuisine)} places have"
        print(f"{count} no cuisine: {', '.join(no_cuisine)}. Add it with `make review`.")
    print(f"Hours unknown: {sum(row['hours'] is None for row in rows)}")
    # If either is not 0, some results are older than the date shown with them.
    ids = [(row["id"], row["name"]) for row in rows]
    no_label = [(name, len(reviews.reviews(one)) - len(reviews.labelled(one))) for one, name in ids]
    print(f"Reviews with no label: {_total(no_label)}. `make ratings` labels the trial places'.")
    unread = [(name, len(set(reviews.counted(one)) - dishes.read(one).keys())) for one, name in ids]
    print(f"Counted reviews not read for dishes: {_total(unread)}. `make dishes` reads the trial places'.")
    # The app shows a place nobody has assessed as it does one with no tag, so only this says which.
    # One whose type was Hawker until the owner corrected it is assessed at the next refresh.
    unassessed = [
        (row["name"], int(_assessed(row["id"], nights) in (None, DateNight.NOT_ASSESSED)))
        for row in rows
        if row["place_type"] != PlaceType.HAWKER
    ]
    print(f"Places with no date night answer: {_total(unassessed)}. `make date-night` decides the trial places'.")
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


def _date_night(place_id: str, its_type: PlaceType, nights: DateNightStore) -> bool | None:
    """True for the tag, or None for no tag, which must not say why there is none.

    Never False, which would say the place is unsuitable. How many reviews suggest a date night is
    Internal: never add it. `its_type` is the corrected one, as no Hawker place can have the tag.
    """
    tagged = _assessed(place_id, nights) is DateNight.YES and its_type != PlaceType.HAWKER
    return True if tagged else None


def _assessed(place_id: str, nights: DateNightStore) -> DateNight | None:
    """The stored answer without its count, which is Internal."""
    stored = nights.answer(place_id)
    return stored[0] if stored else None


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


def _aircon(
    place_id: str,
    hawker_centre: str | None,
    reviews: ReviewStore,
    labels: LabelStore,
    changes: Mapping[str, Any],
) -> dict[str, Any] | None:
    """The stored answer, and whether it is only what is usual for the building.

    It is if the evidence it was worked out from gives another answer, or none. Only hawker centres
    and malls have a usual answer. If there is newer evidence, this cannot tell, so says nothing.
    """
    stored = labels.answer(place_id)
    if not stored:
        return None
    found, updated = stored
    corrected = changes.get("aircon.answer", found.answer)
    if corrected != found.answer:  # what was found does not support the owner's answer
        nothing = {"review_count": 0, "photo_count": 0, "source": None}
        return {**nothing, "answer": corrected, "updated": updated}
    own = decide_aircon(*aircon_evidence(place_id, reviews, labels))
    same_evidence = (own.reviews, own.photos) == (found.reviews, found.photos)
    from_building = same_evidence and found.answer not in (own.answer, Aircon.UNKNOWN)
    usual = AirconSource.HAWKER_CENTRE if hawker_centre else AirconSource.MALL
    return {
        "answer": found.answer,
        "review_count": found.reviews,
        "photo_count": found.photos,
        "source": usual if from_building else None,
        "updated": updated,
    }


def _vouchers(
    place_id: str,
    is_on_list: bool,
    checked: str | None,
    reviews: ReviewStore,
    labels: LabelStore,
    changes: Mapping[str, Any],
    today: date,
) -> dict[str, Any] | None:
    """Whether the place takes CDC vouchers. `checked` is the day the official list was fetched.

    Every stored review is used, not only those Reviews+ counts, because a short one can still know.
    """
    if not checked:
        return None
    topics = labels.topics(place_id)
    said = [(row[1], topics[row[0]].vouchers) for row in reviews.reviews(place_id) if row[0] in topics]
    found = decide_vouchers(is_on_list, checked, said, today)
    corrected = changes.get("cdc_vouchers.answer", found.answer)
    if corrected != found.answer:  # what was found does not support the owner's answer
        by_list = corrected in (Answer.ON_LIST, Answer.NOT_FOUND)
        return {"answer": corrected, "review_count": 0, "date": checked if by_list else None}
    return {"answer": found.answer, "review_count": found.reviews, "date": found.date}


def _peak_times(
    listing: Listing, reviews: ReviewStore, labels: LabelStore, changes: Mapping[str, Any]
) -> dict[str, Any] | None:
    """When the place is crowded. Nothing in either list means "Unknown".

    None also means "Unknown", because some reviews were never collected or read. Every stored review
    is used, not only the ones Reviews+ counts (spec 6.9). They are used only if there are no busiest
    days, so the owner's corrections are needed here already.
    """
    if busiest := changes.get("peak_times.busiest", busiest_days(listing.popular_times)):
        return {"busiest": busiest, "queue_mealtimes": [], "updated": listing.collected}
    collected, topics = reviews.collected(listing.place_id), labels.topics(listing.place_id)
    mealtimes = changes.get("peak_times.queue_mealtimes", queue_mealtimes(topics.values()))
    unread = any(one[0] not in topics for one in reviews.reviews(listing.place_id))
    if not mealtimes and (unread or not collected):
        return None
    updated = collected or listing.collected  # the owner can answer before any review is collected
    return {"busiest": [], "queue_mealtimes": mealtimes, "updated": updated}


def _priced(dish: Dish) -> dict[str, Any]:
    return {
        "name": dish.name,
        "description": dish.description,
        "nett_price": float(dish.nett),
        "estimated": dish.nett_without_charges is not None,
    }


if __name__ == "__main__":
    main()
