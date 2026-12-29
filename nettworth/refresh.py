"""`make refresh`: collect, analyse, check and build the data of all the app's places (story 13).

The app's data file changes only at the end, once everything is labelled and the app builds. If a
run stops before that, run it again: it carries on, and nothing already paid for or read by the AI
is asked for twice.
"""

import json
import os
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager, redirect_stdout
from dataclasses import dataclass, replace
from datetime import date
from functools import partial
from io import TextIOBase
from pathlib import Path
from typing import Any, TextIO

import yaml

from nettworth import apify, postal_codes
from nettworth.ai import AIError, Model, connect_model, latest_version, skip_unreadable
from nettworth.apify import Apify, ApifyError, download_photo
from nettworth.areas import Areas, load_areas
from nettworth.collect import collect_and_tidy
from nettworth.collect_reviews import PHOTOS_PER_PLACE, OverBudget
from nettworth.cuisines import CuisineRules, load_cuisine_rules
from nettworth.date_night_store import DateNightStore
from nettworth.dish_store import DishStore
from nettworth.estimate import Work, estimate_ai
from nettworth.find_dishes import find_dishes
from nettworth.find_dishes import unread as unread_dishes
from nettworth.label_places import label_places, labelled_place, unjudged_photos
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.menu_cuisines import read_menu_cuisines, unread_menus
from nettworth.menu_store import MenuStore
from nettworth.menus import Rates, load_rates
from nettworth.merchant_list import (
    MerchantListError,
    MerchantStore,
    fetch_list,
    update_merchants,
)
from nettworth.onemap import OneMapError, sign_in, walking_seconds
from nettworth.online_menu import Fetch, fetch_page
from nettworth.overrides import Overrides
from nettworth.place_facts import unit_in
from nettworth.place_type import PlaceType, place_type
from nettworth.postal_codes import Locate, PostalCodeStore, why_hidden
from nettworth.public_fields import problems
from nettworth.publish import OUTPUT, OVERRIDES, publish
from nettworth.rate import rate
from nettworth.raw import load_reviews
from nettworth.read_menus import menu_place, photos_to_read, read_menus, unchecked_photos
from nettworth.refresh_run import FOLDER, Run, delete_run, load_run, save_run
from nettworth.review_batches import (
    ReviewSource,
    collect_batches,
    cost_usd,
    plan_batches,
    save_dates,
)
from nettworth.review_items import Item, find_items, needed_photos, summary
from nettworth.review_photos import KEPT, delete_unneeded, keep_photos
from nettworth.reviews import ReviewStore
from nettworth.reviews_plus import calculate
from nettworth.scraper import ScrapeError
from nettworth.selection import find_candidates, is_closed, pick_places
from nettworth.stall_numbers import StallNumberStore, read_stall_numbers, unread_signs
from nettworth.station_walks import (
    StationWalkStore,
    Walk,
    fetch_walks,
    location,
    station_platforms,
)
from nettworth.store import ListingStore
from nettworth.tag_date_night import TaggedPlace, tag_places, tagged_place

ROOT = Path(__file__).parent.parent
LOG = ROOT / "data" / "refresh_log.txt"
SECRETS = ("APIFY_TOKEN", "ONEMAP_EMAIL", "ONEMAP_PASSWORD")
MOST_LOST_PERCENT = 20
DATES = ("basics_updated", "updated", "date")  # these can change at any refresh, even if nothing else does
SHOWN_FROM_LOG = ("AI call", "calls done", "Checking ", "Not joined", "Skipped")
USES = ("review_model", "menu_model", "dish_name_model")  # in ai.yaml
# What is stored for a file the AI cannot read, by the first field of each question's schema.
NOTHING_SEEN: dict[str, Any] = {
    "prices": {"prices": False},
    "aircon": {"aircon": "Unknown"},
    "number": {"number": None},
    "items": {
        "items": [], "charges": "nothing", "service_charge_percent": None, "promotion": False,
    },
}  # fmt: skip

Places = Mapping[str, str | None]  # ID to hawker centre, if any


class RefreshError(Exception):
    pass


@dataclass(frozen=True)
class Outside:
    """Everything a refresh uses beyond this computer's own files, so tests can replace it."""

    collect_listings: Callable[[], None]  # into SQLite
    reviews: ReviewSource
    download: Callable[[str], bytes | None]
    small: Model  # reads reviews, and looks at photos
    reader: Model  # reads menus
    namer: Model  # finds dishes with two names, and cuisines
    fetch: Fetch
    locate: Locate
    walk: Walk
    official_list: Callable[[], bytes]  # of places that take CDC vouchers
    build: Callable[[], None]  # builds the app from the data file, or raises


@dataclass(frozen=True)
class Settings:
    database: Path
    raw: Path  # this run's own folder. Deleted when the run succeeds
    output: Path  # the data file the app is built from
    log: Path
    areas: Areas
    cuisines: CuisineRules
    overrides: Path  # the owner's answers and corrections
    kept: Path  # photos the owner still needs, for `make review`
    rates: Rates
    apify_usd: float
    ai_calls: int


def main() -> None:
    missing = [name for name in SECRETS if not os.environ.get(name)]
    if missing:
        sys.exit(f"Add {' and '.join(missing)} to .env first. A OneMap account is free.")
    ai = yaml.safe_load((ROOT / "ai.yaml").read_text())
    limits = yaml.safe_load((ROOT / "limits.yaml").read_text())
    areas, database = load_areas(ROOT / "areas.yaml"), ROOT / "data" / "nettworth.sqlite"
    settings = Settings(
        database=database,
        raw=FOLDER,
        output=OUTPUT,
        log=LOG,
        areas=areas,
        cuisines=load_cuisine_rules(ROOT / "cuisines.yaml"),
        overrides=OVERRIDES,
        kept=KEPT,
        rates=load_rates(ROOT / "charges.yaml"),
        apify_usd=limits["apify_usd_per_month"],
        ai_calls=limits["ai_calls_per_refresh"],
    )
    try:
        models = {name: _connect(name) for name in {ai[use] for use in USES}}
        check_tested([model.version for model in models.values()], ROOT / "eval" / "report.md")
        small, reader, namer = (models[ai[use]] for use in USES)
        outside = Outside(
            collect_listings=lambda: collect_and_tidy(ListingStore(database), areas, date.today()),
            reviews=Apify(apify.connect(os.environ["APIFY_TOKEN"])),
            download=download_photo,
            small=small,
            reader=reader,
            namer=namer,
            fetch=fetch_page,
            locate=postal_codes.connect(
                os.environ["ONEMAP_EMAIL"], os.environ["ONEMAP_PASSWORD"]
            ),
            walk=partial(
                walking_seconds,
                sign_in(os.environ["ONEMAP_EMAIL"], os.environ["ONEMAP_PASSWORD"]),
            ),
            official_list=fetch_list,
            build=_build_app,
        )
        refresh(outside, settings, date.today())
    except (AIError, ApifyError, OneMapError, OverBudget, RefreshError, ScrapeError) as error:
        sys.exit(
            f"\n{error}\nThe app's data was not changed. "
            "Run `make refresh` again to carry on: finished work is kept."
        )


def _connect(name: str) -> Model:
    model = connect_model(name)

    def is_working() -> bool:
        try:
            return bool(latest_version(name))
        except AIError:
            return False

    ask = skip_unreadable(model.ask_about_file, NOTHING_SEEN, is_working)
    return replace(model, ask_about_file=ask)


def check_tested(versions: Iterable[str], report: Path) -> None:
    """A new version of a model may read worse, so it must pass `make eval` before it is used."""
    tested = report.read_text(encoding="utf-8")
    new = [version for version in versions if version not in tested]
    if new:
        raise RefreshError(f"{', '.join(new)} has not been tested. Run `make eval` first.")


def _build_app() -> None:
    done = subprocess.run(["npm", "run", "build"], cwd=ROOT / "app", capture_output=True, text=True)
    if done.returncode != 0:
        raise RefreshError(f"The app did not build:\n{(done.stdout + done.stderr)[-2000:]}")


def refresh(outside: Outside, settings: Settings, today: date) -> None:
    raw = settings.raw
    corrections = Overrides(settings.overrides)  # first, so that a mistake in it costs nothing
    before = _published(settings.output)
    run = load_run(raw, today)
    stored = {one.place_id for one in ListingStore(settings.database).all()}
    if run and run.places.keys() <= stored:  # or `make listings` has replaced them since
        print(f"Carrying on with the refresh started on {run.started}.", flush=True)
    else:
        print("Collecting listings. This takes several minutes.", flush=True)
        outside.collect_listings()
        picked = pick_places(find_candidates(ListingStore(settings.database).all(), settings.areas))
        delete_run(raw)
        run = Run(today.isoformat(), {p.listing.place_id: p.hawker_centre for p in picked})
        save_run(raw, run)

    listings = {one.place_id: one for one in ListingStore(settings.database).all()}
    reviews = ReviewStore(settings.database)
    corrections.check(listings.keys(), reviews)
    failed_checks = _hidden(run.places, listings, outside.locate, settings)
    hidden = corrections.hidden(run.places, failed_checks)
    shown = {place_id: centre for place_id, centre in run.places.items() if place_id not in hidden}
    if len(shown) * 100 < len(before) * (100 - MOST_LOST_PERCENT):
        delete_run(raw)  # its listings must be wrong, so collect them again next time
        raise RefreshError(
            f"Only {len(shown)} places were found, and the app has {len(before)}. "
            f"That is over {MOST_LOST_PERCENT}% fewer, so something is wrong."
        )

    print("Finding the walk to each place from its nearest stations.", flush=True)
    points = [location(listings[one], corrections.changes(one)) for one in run.places]
    fetch_walks(points, station_platforms(), outside.walk, StationWalkStore(settings.database))

    _agree_cost(run, listings, outside.reviews, corrections, settings, today)
    save_run(raw, run)
    names = {place_id: listings[place_id].name for place_id in run.places}
    collect_batches(
        run, names, outside.reviews, outside.download, reviews, raw, settings.apify_usd
    )
    corrections = Overrides(settings.overrides)  # again, for links given since it started
    with _quietly(settings.log):
        _analyse(run.places, listings, outside, corrections, settings, today)
    if unfinished := _unfinished(run.places, listings, outside, corrections, settings):
        raise RefreshError("\n".join(["Some labels are missing:", *unfinished]))
    save_dates(run, reviews)

    corrections = Overrides(settings.overrides)  # again, for answers given since it started
    hidden = corrections.hidden(run.places, failed_checks)
    shown = {place_id: centre for place_id, centre in run.places.items() if place_id not in hidden}
    voucher_warning = _update_voucher_list(outside.official_list, settings, today)
    _publish(shown, outside.build, settings, today)
    ListingStore(settings.database).save_published(run.places, failed_checks)
    after = _published(settings.output)
    print(_summary(before, after, run, hidden, listings, reviews, today))
    print(_keep_for_review(run.places, settings))
    if voucher_warning:
        print(voucher_warning)
    delete_run(raw)  # only now, because everything in it is labelled and published
    print("The raw reviews and photos are deleted. Run `make deploy` to put the data online.")


def _update_voucher_list(
    fetch: Callable[[], bytes], settings: Settings, today: date
) -> str | None:
    """Fetch the official list. If that fails, the last one is used, and the app shows its date."""
    store = MerchantStore(settings.database)
    try:
        update_merchants(fetch, store, today)
    except MerchantListError as error:
        last = store.checked()
        used = f"The list from {last} was used" if last else "CDC vouchers show Unknown"
        return f"NEEDS ATTENTION: {error}\n{used}. Try `make vouchers`, then `make places`."
    return None


def _keep_for_review(places: Places, settings: Settings) -> str:
    """Keep only the photos that the owner needs to look at. Returns how many items wait."""
    items = _review_items(places, settings)
    keep_photos(needed_photos(items), settings.raw, settings.kept)
    delete_unneeded(needed_photos(items), settings.kept)
    return summary(items)


def _review_items(places: Places, settings: Settings) -> list[Item]:
    centres = {centre.name: centre.postal_code for centre in settings.areas.hawker_centres}
    return find_items(
        places, centres, settings.database, settings.cuisines, settings.rates, settings.overrides
    )


def _published(file: Path) -> dict[str, dict[str, Any]]:
    """The places in the app's data file, by ID."""
    if not file.exists():
        return {}
    return {one["id"]: one for one in json.loads(file.read_text(encoding="utf-8"))["places"]}


def _hidden(
    places: Places, listings: Mapping[str, Listing], locate: Locate, settings: Settings
) -> dict[str, str]:
    """The places that must not be shown, with the reason."""
    print("Checking each place against its postal code.", flush=True)
    store = PostalCodeStore(settings.database, locate)
    centres = {centre.name: centre for centre in settings.areas.hawker_centres}
    reasons = {
        place_id: why_hidden(listings[place_id], centres.get(centre or ""), store)
        for place_id, centre in places.items()
    }
    return {place_id: reason for place_id, reason in reasons.items() if reason}


def _agree_cost(
    run: Run,
    listings: Mapping[str, Listing],
    source: ReviewSource,
    corrections: Overrides,
    settings: Settings,
    today: date,
) -> None:
    """Print what the run will cost, and stop if either limit is too low. Nothing is spent yet."""
    store = ReviewStore(settings.database)
    spent = source.spent_this_month_usd()
    if run.batches is None:
        chosen = [listings[place_id] for place_id in run.places]
        run.batches = plan_batches(chosen, store, settings.apify_usd - spent, today)
    expected = {place: count for batch in run.batches for place, count in batch.expected.items()}
    usd = cost_usd(run.batches)
    print(f"\nApify: about US${usd:.2f}. US${spent:.2f} of US${settings.apify_usd:.2f} is spent.")

    without_number = _without_number(run.places, listings)
    works = []
    for place_id, centre in run.places.items():
        listing, reviews = listings[place_id], expected[place_id]
        hawker = place_type(listing, centre) is PlaceType.HAWKER
        works.append(
            Work(
                reviews=reviews,
                photos=min(PHOTOS_PER_PLACE, reviews),
                website=bool(listing.website) and not hawker
                or bool(corrections.changes(place_id).get("menu.website")),
                needs_number=place_id in without_number,
            )
        )
    steps = estimate_ai(works)
    calls = sum(step.calls for step in steps)
    worth = sum(step.calls * step.usd_each for step in steps)
    print(f"AI: at most about {calls:,} calls. The limit is {settings.ai_calls:,}.")
    print(f"No charge on the Pro plan. At paid prices, about US${worth:.0f}.")
    for step in steps:
        print(f"  {step.calls:>5,}  {step.name}")
    print(flush=True)
    if usd and spent + usd > settings.apify_usd:  # carrying on may have nothing left to buy
        raise OverBudget("Apify would go over the monthly limit in limits.yaml.")
    if calls > settings.ai_calls:
        raise OverBudget("The AI would need more calls than the limit in limits.yaml.")


def _analyse(
    places: Places,
    listings: Mapping[str, Listing],
    outside: Outside,
    corrections: Overrides,
    settings: Settings,
    today: date,
) -> None:
    """Make every label from the reviews and photos. Each step skips what is already done."""
    database, raw = settings.database, settings.raw
    small, namer = outside.small, outside.namer
    names = {place_id: listings[place_id].name for place_id in places}
    reviews, menus = ReviewStore(database), MenuStore(database)
    # First, because the other steps need to know which reviews count.
    rate(names, small.ask, small.version, reviews, raw, today)
    find_dishes(
        names, small.ask, small.version, namer.ask, namer.version, reviews,
        DishStore(database), raw,
    )  # fmt: skip
    label_places(
        [labelled_place(listings[one], centre, settings.areas) for one, centre in places.items()],
        small, small.version, reviews, LabelStore(database), raw, today,
    )  # fmt: skip
    tag_places(_tagged(places, listings, corrections), DateNightStore(database), raw, today)
    read_menus(
        [menu_place(listings[one], centre, corrections) for one, centre in places.items()],
        small, outside.reader, namer, outside.fetch, settings.rates, menus, raw, today,
    )  # fmt: skip
    # Now, not only at the end, because a run that is never finished is deleted after 7 days.
    keep_photos(needed_photos(_review_items(places, settings)), raw, settings.kept)
    read_menu_cuisines(places, namer.ask, namer.version, menus)
    read_stall_numbers(
        _without_number(places, listings), small.ask_about_file, small.version,
        StallNumberStore(database), raw,
    )  # fmt: skip


def _tagged(
    places: Places, listings: Mapping[str, Listing], corrections: Overrides
) -> list[TaggedPlace]:
    return [tagged_place(listings[one], centre, corrections) for one, centre in places.items()]


def _without_number(places: Places, listings: Mapping[str, Listing]) -> dict[str, str]:
    """The hawker stalls with no stall number in their address: ID to name."""
    return {
        one: listings[one].name
        for one, centre in places.items()
        if centre and not unit_in(listings[one].address)
    }


def _unfinished(
    places: Places,
    listings: Mapping[str, Listing],
    outside: Outside,
    corrections: Overrides,
    settings: Settings,
) -> list[str]:
    """What the raw reviews and photos were not read for. They cannot be deleted before that."""
    database, raw, small = settings.database, settings.raw, outside.small
    reviews, labels, menus = ReviewStore(database), LabelStore(database), MenuStore(database)
    nights = DateNightStore(database)
    raw_ids = {one: {review.review_id for review in load_reviews(raw, one)} for one in places}
    every = {review_id for ids in raw_ids.values() for review_id in ids}
    assessed = [
        place.place_id
        for place in _tagged(places, listings, corrections)
        if place.kind is not PlaceType.HAWKER
    ]
    dishes = unread_dishes(places, small.version, reviews, DishStore(database), raw)
    to_check = unchecked_photos(places, small.version, outside.reader.version, menus, raw)
    to_read = photos_to_read(places, small.version, outside.reader.version, menus, raw)
    signs = unread_signs(
        _without_number(places, listings), small.version, StallNumberStore(database), raw
    )
    left = {
        "reviews not labelled for Reviews+": len(every - reviews.labels_made_from().keys()),
        "reviews not read for topics": len(every - labels.topics_made_from().keys()),
        "reviews not read for dishes": sum(map(len, dishes.values())),
        "reviews not read for date night": sum(
            len(raw_ids[one] - nights.read(one)) for one in assessed
        ),
        "photos not judged for aircon": len(unjudged_photos(places, small.version, labels, raw)),
        "photos not checked for prices": len(to_check),
        "menu photos not read": len(to_read),
        "signs not read for stall numbers": len(signs),
        "menus not read for a cuisine": len(unread_menus(places, outside.namer.version, menus)),
        "places with no aircon answer": sum(labels.answer(one) is None for one in places),
        "places with no date night answer": sum(nights.answer(one) is None for one in places),
        "places whose menu was not looked for": sum(menus.menu(one) is None for one in places),
    }
    return [f"  {count} {what}" for what, count in left.items() if count]


def _publish(places: Places, build: Callable[[], None], settings: Settings, today: date) -> None:
    """Write the app's data file and build the app. Puts the old file back if anything fails."""
    staged = settings.raw / "public" / "places.json"
    publish(
        places, settings.database, settings.cuisines, settings.rates, settings.overrides,
        staged, today,
    )  # fmt: skip
    if found := problems(staged.parent):
        raise RefreshError("\n".join(["The data file has fields that must not be public:", *found]))
    old = settings.output.read_bytes() if settings.output.exists() else None
    settings.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        settings.output.write_bytes(staged.read_bytes())
        build()
    except BaseException:  # including Ctrl-C
        if old is None:
            settings.output.unlink(missing_ok=True)
        else:
            settings.output.write_bytes(old)
        raise


def _summary(
    before: Mapping[str, dict[str, Any]],
    after: Mapping[str, dict[str, Any]],
    run: Run,
    hidden: Mapping[str, str],
    listings: Mapping[str, Listing],
    reviews: ReviewStore,
    today: date,
) -> str:
    gone = [one for one in before if one not in after]
    closed = [one for one in gone if one in listings and is_closed(listings[one])]
    left_out = [one for one in gone if one not in closed and one not in hidden]
    kept = [one for one in after if one in before]
    groups = {
        "added": [after[one]["name"] for one in after if one not in before],
        "changed": [
            after[one]["name"]
            for one in kept
            if _without_dates(after[one]) != _without_dates(before[one])
        ],
        "closed": [before[one]["name"] for one in closed],
        "no longer among the most reviewed, or not found": [
            before[one]["name"] for one in left_out
        ],
        "hidden until fixed": [f"{listings[one].name}: {why}" for one, why in hidden.items()],
        "failed: no reviews came back": [
            listings[one].name for batch in run.batches or [] for one in batch.failed
        ],
    }
    tallies: Counter[str] = Counter()
    for one in after:
        tallies.update(calculate(reviews.labelled(one), today).excluded)
    lines = [f"\n{len(after)} places are in the app's data file."]
    for title, found in groups.items():
        lines.append(f"{len(found)} {title}{':' if found else ''}")
        lines += [f"  {name}" for name in found]
    excluded = ", ".join(f"{count} {label}" for label, count in tallies.most_common())
    lines.append(f"Reviews left out of Reviews+: {excluded or 'none'}")
    return "\n".join(lines)


def _without_dates(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _without_dates(one) for key, one in value.items() if key not in DATES}
    return value


class _Log(TextIOBase):
    """Writes everything to a file, and shows only the lines about progress."""

    def __init__(self, file: TextIO, screen: TextIO) -> None:
        self._file, self._screen, self._line = file, screen, ""

    def write(self, text: str) -> int:
        self._file.write(text)
        *lines, self._line = (self._line + text).split("\n")
        for line in lines:
            if any(words in line for words in SHOWN_FROM_LOG):
                print(line, file=self._screen, flush=True)
        return len(text)


@contextmanager
def _quietly(log: Path) -> Iterator[None]:
    """The steps print several lines for each place, which is too much for 200 places."""
    print(f"Everything found is listed in {log}.", flush=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as file, redirect_stdout(_Log(file, sys.stdout)):
        yield


if __name__ == "__main__":
    main()
