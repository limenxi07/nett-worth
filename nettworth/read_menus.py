"""`make menus`: read the trial places' menus, then print nett prices and typical spend.

A restaurant's menu comes from its own website, and photos only add promotions. A cafe's or bar's
comes from customers' photos, unless its website lists far more dishes. A hawker stall's comes from
photos. If one source gives no menu, the other is used.
"""

import sys
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path

import yaml

from nettworth import price_check
from nettworth.ai import AIError, Model, ask_all, connect_model
from nettworth.dish_names import MENU_INSTRUCTIONS, find_menu_repeats
from nettworth.listings import Listing
from nettworth.menu_cuisines import read_menu_cuisines
from nettworth.menu_reading import PAGE_INSTRUCTIONS, PHOTO_INSTRUCTIONS, made_from_hash, read_file
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import (
    Dish,
    Menu,
    PhotoReading,
    Rates,
    add_promotions,
    build_menu,
    build_online_menu,
    join_repeats,
    load_rates,
)
from nettworth.online_menu import Fetch, Fetched, MenuPage, fetch_page, find_menu_pages
from nettworth.overrides import Overrides
from nettworth.place_type import PlaceType, place_type
from nettworth.raw import RAW, photo_file, stored_photos
from nettworth.reviews import Photo
from nettworth.spend import Spend, typical_spend
from nettworth.store import ListingStore

ROOT = Path(__file__).parent.parent
WEBSITES_AT_ONCE = 8
FAR_MORE = 2  # a cafe's website is used if it lists this many times the dishes in its photos


@dataclass(frozen=True)
class MenuPlace:
    place_id: str
    name: str
    type: PlaceType
    google_range: str  # such as "$10–20", or empty if Google gave none
    website: str  # empty if Google lists none
    menu_link: str = ""  # the owner's link to the menu, used instead of the website


@dataclass(frozen=True)
class _FoundPage:
    place_id: str
    page: MenuPage
    position: int
    file: Path
    made_from: str


def main() -> None:
    models = yaml.safe_load((ROOT / "ai.yaml").read_text())
    rates = load_rates(ROOT / "charges.yaml")
    database = ROOT / "data" / "nettworth.sqlite"
    try:
        places, store = _trial_places(database), MenuStore(database)
        names = connect_model(models["dish_name_model"])
        read_menus(
            places,
            connect_model(models["review_model"]),
            connect_model(models["menu_model"]),
            names,
            fetch_page,
            rates,
            store,
            RAW,
            date.today(),
        )
        ids = [place.place_id for place in places]
        read_menu_cuisines(ids, names.ask, names.version, store)
    except AIError as error:
        sys.exit(f"{error}\nPhotos already read are saved. Run `make menus` again to carry on.")


def _trial_places(database: Path) -> list[MenuPlace]:
    listings = {listing.place_id: listing for listing in ListingStore(database).all()}
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    corrections = Overrides(ROOT / "overrides.yaml")
    return [
        menu_place(listings[one["place_id"]], one["hawker_centre"], corrections) for one in trial
    ]


def menu_place(
    listing: Listing, hawker_centre: str | None, corrections: Overrides
) -> MenuPlace:
    return MenuPlace(
        listing.place_id,
        listing.name,
        place_type(listing, hawker_centre),
        listing.price_level,
        listing.website,
        corrections.changes(listing.place_id).get("menu.website") or "",
    )


def read_menus(
    places: Sequence[MenuPlace],
    checker: Model,
    reader: Model,
    namer: Model,
    fetch: Fetch,
    rates: Rates,
    store: MenuStore,
    raw: Path,
    today: date,
) -> None:
    """Read anything not read before, then work out, save and print each place's menu.

    `checker` finds the photos that show a price, `reader` reads them and websites, and `namer`
    finds dishes with two names.
    """
    _check_photos(places, checker, reader.version, store, raw)
    _read_photos(places, reader, checker.version, store, raw)
    photos = {place.place_id: store.readings(place.place_id) for place in places}
    menus = {p.place_id: build_menu(photos[p.place_id], p.type, rates) for p in places}

    online = [
        p
        for p in places
        if p.type is not PlaceType.HAWKER or not menus[p.place_id] or p.menu_link
    ]
    _read_websites(online, reader, fetch, store, raw, today)
    for place in online:
        pages = store.page_readings(place.place_id)
        menu = build_online_menu(pages, place.menu_link or place.website, place.type, rates)
        if menu and _prefer_website(menu, menus[place.place_id], place):
            menus[place.place_id] = add_promotions(
                menu, pages, photos[place.place_id], place.type, rates, today
            )

    joined = _join_repeats(places, menus, namer, store)
    for place in places:
        menu = menus[place.place_id]
        spend = typical_spend(menu, place.google_range, place.type)
        opened = store.pages_opened(place.place_id) if menu and menu.website else None
        updated = opened or today.isoformat()
        store.save_menu(place.place_id, PlaceMenu(place.type, menu, spend, updated))
        print("\n" + _describe(place, menu, spend))
    readable = [menu for menu in menus.values() if menu]
    from_websites = sum(menu.website is not None for menu in readable)
    print(
        f"\n{len(readable)} of {len(places)} places have a readable menu "
        f"({len(readable) - from_websites} from photos, {from_websites} from websites)"
    )
    print("\n".join(joined))


def _join_repeats(
    places: Sequence[MenuPlace],
    menus: dict[str, Menu | None],
    namer: Model,
    store: MenuStore,
) -> list[str]:
    """List each dish once in `menus`, asking the AI about places whose dish names have changed.

    Returns what was joined and what was not, for the owner to check.
    """
    names = {
        place.place_id: sorted(dish.name for dish in menu.dishes)
        for place in places
        if (menu := menus[place.place_id])
    }
    made_from = {
        place_id: sha256(f"{namer.version}\n{MENU_INSTRUCTIONS}\n{listed}".encode()).hexdigest()
        for place_id, listed in names.items()
    }
    todo = [one for one in names if store.names(one)[0] != made_from[one]]
    print(f"Checking {len(todo)} menus for dishes listed twice (1 or 2 AI calls each).", flush=True)
    ask_all(
        todo,
        lambda place_id: find_menu_repeats(names[place_id], namer.ask),
        lambda place_id, use: store.save_names(place_id, made_from[place_id], use),
    )

    lines = []
    for place in places:
        if not (menu := menus[place.place_id]):
            continue
        use = store.names(place.place_id)[1]
        menus[place.place_id] = after = join_repeats(menu, use)
        left = {dish.name for dish in after.dishes}
        for repeat, chosen in use.items():
            differ = "Not joined, because the prices differ: "
            lines.append(
                f"{place.name}: {differ}{repeat} and {chosen}"
                if repeat in left
                else f"{place.name}: {repeat} is {chosen}"
            )
    return lines


def _prefer_website(website: Menu, photos: Menu | None, place: MenuPlace) -> bool:
    """A cafe's or bar's website may list only part of the menu, such as what it delivers."""
    if place.type is PlaceType.RESTAURANT or place.menu_link or not photos:
        return True
    return len(website.dishes) >= FAR_MORE * len(photos.dishes)


def unchecked_photos(
    places: Iterable[str], check_model: str, model: str, store: MenuStore, raw: Path
) -> list[Photo]:
    """The places' photos that no model has looked at for prices yet."""
    checked = store.price_checks(price_check.made_from(check_model))
    unread = _unread_photos(places, model, store, raw)
    return [photo for _, photo in unread if photo.photo_id not in checked]


def photos_to_read(
    places: Iterable[str], check_model: str, model: str, store: MenuStore, raw: Path
) -> list[tuple[str, Photo]]:
    """(place ID, photo) for each photo that shows a price and has not been read yet."""
    checked = store.price_checks(price_check.made_from(check_model))
    unread = _unread_photos(places, model, store, raw)
    return [found for found in unread if checked.get(found[1].photo_id)]


def _unread_photos(
    places: Iterable[str], model: str, store: MenuStore, raw: Path
) -> list[tuple[str, Photo]]:
    done = store.already_read(_photo_hash(model))
    return [
        (place_id, photo)
        for place_id in places
        for photo in stored_photos(raw, place_id)
        if (photo.photo_id, place_id) not in done
    ]


def _photo_hash(model: str) -> str:
    """Changes with the instructions, schema or model, so any change means reading photos again."""
    return made_from_hash(model, PHOTO_INSTRUCTIONS)


def _check_photos(
    places: Sequence[MenuPlace],
    checker: Model,
    model: str,
    store: MenuStore,
    raw: Path,
) -> None:
    """Find the photos that show a price, with a small model."""
    ids = [place.place_id for place in places]
    todo = unchecked_photos(ids, checker.version, model, store, raw)
    print(f"{len(todo)} AI calls to check {len(todo)} photos for prices.", flush=True)
    made_from = price_check.made_from(checker.version)
    ask_all(
        todo,
        lambda photo: price_check.shows_a_price(
            photo_file(raw, photo.photo_id), checker.ask_about_file
        ),
        lambda photo, shows: store.save_price_check(photo.photo_id, shows, made_from),
    )


def _read_photos(
    places: Sequence[MenuPlace],
    reader: Model,
    check_model: str,
    store: MenuStore,
    raw: Path,
) -> None:
    ids = [place.place_id for place in places]
    todo = photos_to_read(ids, check_model, reader.version, store, raw)
    print(f"{len(todo)} AI calls to read the {len(todo)} photos with prices.", flush=True)
    made_from = _photo_hash(reader.version)

    def save(found: tuple[str, Photo], reading: PhotoReading) -> None:
        place_id, photo = found
        store.save_reading(photo.photo_id, place_id, photo.date, made_from, reading)

    def read(found: tuple[str, Photo]) -> PhotoReading:
        file = photo_file(raw, found[1].photo_id)
        return read_file(file, PHOTO_INSTRUCTIONS, reader.ask_about_file)

    ask_all(todo, read, save)


def _read_websites(
    places: Sequence[MenuPlace],
    reader: Model,
    fetch: Fetch,
    store: MenuStore,
    raw: Path,
    today: date,
) -> None:
    """Find the menu pages on these places' websites, and read any that are new or changed."""
    with ThreadPoolExecutor(max_workers=WEBSITES_AT_ONCE) as pool:
        found = list(pool.map(lambda place: _find_pages(place, fetch), places))

    folder = raw / "pages"
    folder.mkdir(parents=True, exist_ok=True)
    todo: list[_FoundPage] = []
    for place, (pages, all_opened) in zip(places, found, strict=True):
        done = store.pages_read(place.place_id)
        # If not, a missing page may only be slow, so keep what was read there last time.
        if all_opened or _has_moved(place, store):
            store.forget_pages(place.place_id, done.keys() - {page.url for page in pages})
        for position, page in enumerate(pages):
            made_from = made_from_hash(
                reader.version, PAGE_INSTRUCTIONS, sha256(page.content).hexdigest()
            )
            if done.get(page.url) != made_from:
                file = folder / f"{sha256(page.content).hexdigest()}.{page.kind}"
                file.write_bytes(page.content)
                todo.append(_FoundPage(place.place_id, page, position, file, made_from))
    print(f"{len(todo)} AI calls to read {len(todo)} website pages.", flush=True)

    def save(found: _FoundPage, reading: PhotoReading) -> None:
        store.save_page(
            found.place_id, found.page.url, found.position, found.made_from, reading
        )

    ask_all(
        todo, lambda found: read_file(found.file, PAGE_INSTRUCTIONS, reader.ask_about_file), save
    )
    for place, (pages, _) in zip(places, found, strict=True):
        for page in pages:
            store.date_page(place.place_id, page.url, page.updated, today.isoformat())


def _has_moved(place: MenuPlace, store: MenuStore) -> bool:
    """Whether the stored pages came from another address than the one to read now."""
    saved = store.menu(place.place_id)
    last = saved.menu.website if saved and saved.menu else None
    if place.menu_link:
        return last != place.menu_link
    return last not in (None, place.website)


def _find_pages(place: MenuPlace, fetch: Fetch) -> tuple[list[MenuPage], bool]:
    """The menu pages on the place's website or at the owner's link, and whether every address
    tried could be opened."""
    all_opened = True

    def watch(url: str) -> Fetched | None:
        nonlocal all_opened
        fetched = fetch(url)
        all_opened = all_opened and fetched is not None
        return fetched

    try:
        address = place.menu_link or place.website
        return find_menu_pages(address, watch, is_menu=bool(place.menu_link)), all_opened
    except ValueError:  # an address that is not one, such as "http://[menu]"
        return [], False


def _describe(place: MenuPlace, menu: Menu | None, spend: Spend | None) -> str:
    lines = [f"{place.name} ({place.type})"]
    if spend:
        warning = " | Prices may have changed" if spend.may_have_changed else ""
        band = f"{spend.band}{_est(spend.estimated)}"
        lines.append(f"  Typical spend: {band}, {spend.source}{warning}")
    else:
        lines.append("  Typical spend: Unknown")
    if not menu:
        return "\n".join([*lines, "  No menu found"])
    source = f"Photo posted: {menu.photo_posted or 'date unknown'}"
    if menu.website:
        source = f"From {menu.website}"
    lines.append(f"  {menu.charges}. {source}")
    lines += [_describe_dish(dish) for dish in menu.dishes]
    if menu.promotions:
        lines.append("  Promotions:")
        lines += [f"{_describe_dish(p.dish)} ({_month(p.posted)})" for p in menu.promotions]
    return "\n".join(lines)


def _describe_dish(dish: Dish) -> str:
    price = f"${dish.nett}{_est(dish.nett_without_charges is not None)}"
    kinds = f" [{', '.join(dish.kinds)}]" if dish.kinds else ""
    return f"  {price:>12}  {dish.type:<7}  {dish.name}{kinds}"


def _month(posted: str | None) -> str:
    return f"{date.fromisoformat(posted):%B %Y}" if posted else "date unknown"


def _est(estimated: bool) -> str:
    return " est." if estimated else ""


if __name__ == "__main__":
    main()
