"""`make menus`: read the trial places' menu photos, then print nett menus and typical spend."""

import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import yaml

from nettworth.ai import AIError, AskAboutPhoto, ask_all, connect_to_photos
from nettworth.menu_reading import INSTRUCTIONS, SCHEMA, read_photo
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import Charges, Menu, PhotoReading, Rates, build_menu
from nettworth.place_type import PlaceType, place_type
from nettworth.raw import RAW, load_reviews
from nettworth.reviews import Photo
from nettworth.spend import Spend, typical_spend
from nettworth.store import ListingStore

ROOT = Path(__file__).parent.parent


@dataclass(frozen=True)
class TrialPlace:
    place_id: str
    name: str
    type: PlaceType
    google_range: str  # such as "$10–20", or empty if Google gave none


def main() -> None:
    model = yaml.safe_load((ROOT / "ai.yaml").read_text())["model"]
    charges = yaml.safe_load((ROOT / "charges.yaml").read_text())
    rates = Rates(
        service_charge=Decimal(charges["service_charge_percent"]) / 100,
        gst=Decimal(charges["gst_percent"]) / 100,
    )
    database = ROOT / "data" / "nettworth.sqlite"
    try:
        read_menus(
            _trial_places(database),
            connect_to_photos(model),
            model,
            rates,
            MenuStore(database),
            RAW,
            date.today(),
        )
    except AIError as error:
        sys.exit(f"{error}\nPhotos already read are saved. Run `make menus` again to carry on.")


def _trial_places(database: Path) -> list[TrialPlace]:
    listings = {listing.place_id: listing for listing in ListingStore(database).all()}
    places = []
    for trial in yaml.safe_load((ROOT / "trial_places.yaml").read_text()):
        listing = listings[trial["place_id"]]
        its_type = place_type(listing, trial["hawker_centre"])
        places.append(TrialPlace(listing.place_id, trial["name"], its_type, listing.price_level))
    return places


def read_menus(
    places: Sequence[TrialPlace],
    ask: AskAboutPhoto,
    model: str,
    rates: Rates,
    store: MenuStore,
    raw: Path,
    today: date,
) -> None:
    """Read any photos not read before, then work out, save and print each place's menu."""
    _read_photos(places, ask, model, store, raw)

    readable = 0
    for place in places:
        menu = build_menu(store.readings(place.place_id), place.type, rates)
        spend = typical_spend(menu, place.google_range)
        store.save_menu(place.place_id, PlaceMenu(place.type, menu, spend, today.isoformat()))
        readable += menu is not None
        print("\n" + _describe(place, menu, spend))
    print(f"\n{readable} of {len(places)} places have a readable menu")


def _read_photos(
    places: Sequence[TrialPlace], ask: AskAboutPhoto, model: str, store: MenuStore, raw: Path
) -> None:
    # Changes with the instructions, schema or model, so any change means reading photos again.
    made_from = sha256(f"{model}\n{INSTRUCTIONS}\n{SCHEMA}".encode()).hexdigest()
    done = store.already_read(made_from)
    photos = {
        photo.photo_id: (place.place_id, photo)
        for place in places
        for review in load_reviews(raw, place.place_id)
        for photo in review.photos
        if _file(raw, photo).exists()
    }
    todo = [found for photo_id, found in photos.items() if photo_id not in done]
    print(
        f"{len(todo)} AI calls to read {len(todo)} photos. "
        f"{len(photos) - len(todo)} were already read.",
        flush=True,
    )

    def save(found: tuple[str, Photo], reading: PhotoReading) -> None:
        place_id, photo = found
        store.save_reading(photo.photo_id, place_id, photo.date, made_from, reading)

    ask_all(todo, lambda found: read_photo(_file(raw, found[1]), ask), save)


def _file(raw: Path, photo: Photo) -> Path:
    return raw / "photos" / f"{photo.photo_id}.jpg"


def _describe(place: TrialPlace, menu: Menu | None, spend: Spend | None) -> str:
    lines = [f"{place.name} ({place.type})"]
    if spend:
        warning = " | Prices may have changed" if spend.may_have_changed else ""
        band = f"{spend.band}{_est(spend.estimated)}"
        lines.append(f"  Typical spend: {band}, {spend.source}{warning}")
    else:
        lines.append("  Typical spend: Unknown")
    if not menu:
        return "\n".join([*lines, "  No menu found"])
    lines.append(f"  {menu.charges}. Photo posted: {menu.photo_posted or 'date unknown'}")
    for dish in menu.dishes:
        price = f"${dish.nett}{_est(menu.charges is Charges.ESTIMATED)}"
        kinds = f" [{', '.join(dish.kinds)}]" if dish.kinds else ""
        lines.append(f"  {price:>12}  {dish.type:<7}  {dish.name}{kinds}")
    return "\n".join(lines)


def _est(estimated: bool) -> str:
    return " est." if estimated else ""


if __name__ == "__main__":
    main()
