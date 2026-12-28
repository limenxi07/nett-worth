"""`make review`: a page on this computer where the owner settles what the app could not.

Every answer is saved at once, as an entry in `overrides.yaml`, or in `mrt_by_hand.yaml` or
`mrt_transfers.yaml` if it is about trains. The app's data file is written again, so the next
`make deploy` puts it online. The page itself is never part of the app.
"""

import json
import re
import sys
import webbrowser
from collections.abc import Callable, Mapping, Sequence
from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.parse import parse_qs, urlparse

from nettworth.areas import load_areas
from nettworth.corrections import correct_menu
from nettworth.cuisines import MOST_LABELS, CuisineRules, find_cuisines, load_cuisine_rules
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.menu_store import MenuStore
from nettworth.menus import Charges, Rates, load_rates, same_dish
from nettworth.mrt_table import BY_HAND, NETWORK, TIMES, TRANSFERS
from nettworth.mrt_table import OUTPUT as STATIONS
from nettworth.override_file import DISHES, Entry, add_answer, entry_id, save_entries
from nettworth.override_file import set_dish, set_field
from nettworth.overrides import Overrides, load_entries
from nettworth.place_facts import found_cuisines, tidy_address, with_postal_code
from nettworth.place_type import PlaceType, place_type
from nettworth.public_fields import REVIEW_SCREEN
from nettworth.publish import OUTPUT, OVERRIDES, ROOT, load_trial, publish_current
from nettworth.raw import RAW
from nettworth.refresh_run import FOLDER
from nettworth.review_items import Item, Kind, find_items, last_collected, needed_photos
from nettworth.review_photos import KEPT, delete_unneeded, find_photo
from nettworth.review_trains import RIDE, WALK, TrainReview
from nettworth.reviews import ReviewStore
from nettworth.store import ListingStore

HOST, PORT = "127.0.0.1", 8128  # this address can only be opened on this computer
PAGE = Path(__file__).parent / "review_screen.html"
MOST_BYTES = 100_000
CHARGES = {
    "nett": Charges.NETT,
    "both": Charges.ADDED,
    "service": Charges.SERVICE_ADDED,
    "gst": Charges.GST_ADDED,
}
FIELDS = ("name", "address", "place_type", "cuisines", "menu.charges", "hide")
DISH_FIELDS = ("name", "nett_price", "hide")


class Refused(Exception):
    """The answer cannot be saved. The words are for the owner."""


@dataclass(frozen=True)
class Settings:
    database: Path
    trial: Mapping[str, str | None]
    centres: Mapping[str, str]  # each hawker centre's postal code
    rules: CuisineRules
    rates: Rates
    overrides: Path
    output: Path
    kept: Path  # photos kept for waiting items
    photos: Sequence[Path]  # other folders to look for photos in
    run: Path  # the refresh's own folder. It exists only while a refresh is unfinished
    trains: TrainReview


class Screen:
    """Everything the page shows and does, without the web server."""

    def __init__(self, settings: Settings, today: Callable[[], date] = date.today) -> None:
        self._settings, self._today = settings, today
        self.trains = settings.trains
        self.notes: list[str] = []  # what to check about the last thing saved

    def state(self) -> dict[str, Any]:
        items, entries = self._items(), self._entries()
        places = self._places()
        return {
            "updated": last_collected(self._centres(), self._settings.database),
            "refreshing": self._refreshing(),
            "notes": self.notes,
            "kinds": [*Kind, RIDE, WALK],
            "items": [self._shown(one) for one in items] + self.trains.items(),
            "entries": sorted([
                {
                    "id": entry_id(one),
                    "place_id": one["place_id"],
                    "place": _name(one, places),
                    "date": str(one["date"]),
                    "says": _describe(one),
                    "item": next((_key(i) for i in items if i.answer == one), None),
                }
                for one in reversed(entries)  # the newest are at the end of the file
            ] + self.trains.entries(), key=lambda one: str(one["date"]), reverse=True),  # fmt: skip
            "places": [{"id": id_, "name": one.name} for id_, one in places.items()],
        }

    def answer(self, key: str, answer: str, typed: str = "") -> None:
        if key in [one["key"] for one in self.trains.items()]:
            try:
                self.trains.answer(key, answer, typed.strip(), self._today())
            except ValueError as error:
                raise Refused(str(error)) from error
            self.notes = []
            return
        item = next((one for one in self._items() if _key(one) == key), None)
        if not item:
            raise Refused("This item is no longer there. Reload the page.")
        listing = self._places()[item.place_id]
        entry = {**self._new_entry(listing), "item": item.record}
        entry |= _changes(item, listing, answer, typed.strip(), self._today())
        self._save(add_answer(self._entries(), entry))
        self._check_spelling(entry["change"]["cuisines"] if answer == "cuisines" else "")

    def undo(self, entry: str) -> None:
        try:
            undone = self.trains.undo(entry)
        except ValueError as error:
            raise Refused(str(error)) from error
        if undone:
            self.notes = []
            return
        entries = self._entries()
        left = [one for one in entries if entry_id(one) != entry]
        if len(left) == len(entries):
            raise Refused("This answer has changed since. Reload the page.")
        self._save(left)
        self.notes = []

    def correct(self, place_id: str, field: str, value: Any, dish: str = "") -> None:
        """Correct one field of a place or dish, or go back to what the app finds, with None."""
        listing = self._places().get(place_id)
        if not listing or field not in (DISH_FIELDS if dish else FIELDS):
            raise Refused("There is no such place or field.")
        if field == "cuisines" and value is not None:
            _check_cuisines(value)
        if field == "menu.charges" and value not in (None, *CHARGES.values()):
            raise Refused("Choose what the menu says about charges, not an estimate.")
        entries, new = self._entries(), self._new_entry(listing)
        if dish:
            self._save(set_dish(entries, new, dish, field, value))
        else:
            self._save(set_field(entries, new, field, value))
        self._check_spelling(value if field == "cuisines" and value else "")

    def place(self, place_id: str) -> dict[str, Any]:
        """The fields of one place that can be corrected here, as the app shows them now."""
        settings, listing = self._settings, self._places().get(place_id)
        if not listing:
            raise Refused("There is no such place.")
        corrections = Overrides(settings.overrides)
        changes = corrections.changes(place_id)
        failed = ListingStore(settings.database).published()[1]
        menus = MenuStore(settings.database)
        its_type = changes.get("place_type") or place_type(listing, self._centres()[place_id])
        early = {name: one for name, one in changes.items() if name in ("menu.charges", "place_type")}
        saved, _ = correct_menu(
            menus.menu(place_id), early, its_type, listing.price_level, settings.rates
        )
        menu = saved.menu if saved else None
        cuisines = changes.get("cuisines")
        if cuisines is None:
            cuisines = found_cuisines(
                listing, ReviewStore(settings.database), LabelStore(settings.database), menus,
                settings.rules,
            ).labels  # fmt: skip
        by_name = {same_dish(name): one for name, one in changes.get(DISHES, {}).items()}
        return {
            "id": place_id,
            "hidden": place_id in corrections.hidden([place_id], failed),
            "fails_check": place_id in failed,
            "corrected": [one for one in FIELDS if one in changes]
            + ["hide"] * (corrections.hides(place_id) or corrections.shows(place_id)),
            "fields": {
                "name": changes.get("name") or listing.name,
                "address": changes.get("address") or tidy_address(listing),
                "place_type": its_type,
                "cuisines": ", ".join(cuisines),
                "menu.charges": menu.charges if menu else None,
            },
            "place_types": list(PlaceType),
            "charges": list(CHARGES.values()),
            "dishes": [
                {
                    "dish": one.name,
                    "name": change.get("name", one.name),
                    "nett_price": f"{change.get('nett_price', one.nett):.2f}",
                    "hide": change.get("hide", False),
                    "same_as": change.get("same_as"),
                    "corrected": [field for field in DISH_FIELDS if field in change],
                }
                for one in (menu.dishes if menu else ())
                for change in [by_name.get(same_dish(one.name), {})]
            ],
        }

    def photo(self, photo: str) -> bytes | None:
        if not re.fullmatch(r"[\w-]+", photo):
            return None  # never a path to another file
        file = self._photo_file(photo)
        return file.read_bytes() if file else None

    def _check_spelling(self, cuisines: str) -> None:
        """A cuisine that cuisines.yaml does not have may be right, or a typing mistake."""
        names = [] if cuisines == "none" else [one.strip() for one in cuisines.split(",")]
        new = find_cuisines((), (), self._settings.rules, menu=[one for one in names if one]).new
        self.notes = [f"New cuisine: {one}. Is it spelled right?" for one in new]

    def _items(self) -> list[Item]:
        one = self._settings
        return find_items(
            one.trial, one.centres, one.database, one.rules, one.rates, one.overrides
        )

    def _entries(self) -> list[Entry]:
        return load_entries(self._settings.overrides)

    def _centres(self) -> Mapping[str, str | None]:
        """The app's places, hidden ones included: ID to hawker centre, if any."""
        return ListingStore(self._settings.database).published()[0] or self._settings.trial

    def _places(self) -> dict[str, Listing]:
        ids = self._centres()
        listings = ListingStore(self._settings.database).all()
        found = [one for one in listings if one.place_id in ids and not one.closed]
        return {one.place_id: one for one in sorted(found, key=lambda one: one.name.casefold())}

    def _new_entry(self, listing: Listing) -> Entry:
        return {"place_id": listing.place_id, "name": listing.name, "date": self._today()}

    def _refreshing(self) -> bool:
        return (self._settings.run / "run.json").exists()

    def _photo_file(self, photo: str) -> Path | None:
        return find_photo(photo, (self._settings.kept, *self._settings.photos))

    def _save(self, entries: Sequence[Entry]) -> None:
        """Save, check and publish. If anything is wrong, nothing changes."""
        settings = self._settings
        old = settings.overrides.read_bytes() if settings.overrides.exists() else None
        try:
            save_entries(settings.overrides, entries)
            if self._refreshing():  # its labels are half made. It publishes these answers itself
                Overrides(settings.overrides)
            else:
                with redirect_stdout(StringIO()):
                    publish_current(
                        settings.database, settings.trial, settings.rules, settings.rates,
                        settings.overrides, settings.output, self._today(),
                    )  # fmt: skip
        except BaseException as error:
            if old is None:
                settings.overrides.unlink(missing_ok=True)
            else:
                settings.overrides.write_bytes(old)
            if isinstance(error, SystemExit):  # how the checks report a mistake
                raise Refused(_in_words(str(error))) from error
            raise
        if not self._refreshing():  # it does this when it ends, once every menu is read
            delete_unneeded(needed_photos(self._items()), settings.kept)

    def _shown(self, item: Item) -> dict[str, Any]:
        answer = item.answer
        return {
            "key": _key(item),
            "kind": item.kind,
            "state": item.state,
            "place_id": item.place_id,
            "place": item.place,
            "collected": item.collected,
            "answered": answer and {
                "date": str(answer["date"]),
                "data": str(answer["item"]["data"]),
                "says": _describe(answer),
            },
            "evidence": [
                {
                    "title": one.title,
                    "facts": one.facts,
                    "links": one.links,
                    "photos": [photo for photo in one.photos if self._photo_file(photo)],
                    "deleted": sum(not self._photo_file(photo) for photo in one.photos),
                }
                for one in item.evidence
            ],
        }  # fmt: skip


def _in_words(mistakes: str) -> str:
    """The mistakes without the heading and place IDs, which are for someone editing the file."""
    heading, *lines = mistakes.splitlines()
    return "\n".join(re.sub(r"^\s*[\w-]+: (menu\.dishes )?", "", one) for one in lines) or heading


def _key(item: Item) -> str:
    return json.dumps([item.kind, item.place_id, *item.dishes], ensure_ascii=False)


def _name(entry: Entry, places: Mapping[str, Listing]) -> str:
    place = places.get(entry["place_id"])
    return place.name if place else str(entry.get("name") or entry["place_id"])


def _changes(item: Item, listing: Listing, answer: str, typed: str, today: date) -> Entry:
    """What this answer adds to the entry. An answer may change nothing in the app."""
    match item.kind, answer:
        case Kind.CHARGES, ("nett" | "both" | "service" | "gst"):
            return {"change": {"menu.charges": str(CHARGES[answer])}}
        case Kind.HIDDEN, "postal code":
            if not re.fullmatch(r"\d{6}", typed):
                raise Refused("A postal code has 6 digits.")
            return {"hide": False, "change": {"address": with_postal_code(listing, typed)}}
        case Kind.HIDDEN, ("show" | "hide"):
            return {"hide": answer == "hide"}
        case Kind.PAIR, ("first" | "second"):
            repeat, chosen = item.dishes
            if answer == "second":
                return {"change": {DISHES: {repeat: {"same_as": chosen}}}}
            # Keep the right price's own row, so that it still follows the menu's charges.
            return {"change": {DISHES: {chosen: {"same_as": repeat}, repeat: {"name": chosen}}}}
        case Kind.NO_MENU, "link":
            return {"change": {"menu.website": typed}}
        case Kind.CUISINE, "cuisines":
            _check_cuisines(typed)
            return {"change": {"cuisines": typed}}
        case Kind.CUISINE, "none":
            return {"change": {"cuisines": "none"}}
        case Kind.AIRCON, ("Yes" | "No" | "Partial"):
            return {"change": {"aircon.answer": answer, "aircon.updated": today}}
        case (Kind.PAIR, "two") | (Kind.NO_MENU, "none"):
            return {}
    raise Refused("That is not an answer to this item.")


def _check_cuisines(typed: str) -> None:
    names = [name for name in typed.split(",") if name.strip()]
    if not 1 <= len(names) <= MOST_LABELS:
        raise Refused(f'Type 1 to {MOST_LABELS} cuisines with commas between them, or "none".')


def _describe(entry: Mapping[str, Any]) -> list[str]:
    """What an entry does, in words."""
    says = []
    item, change = entry.get("item") or {}, entry.get("change") or {}
    if "hide" in entry:
        says.append("Hide this place" if entry["hide"] else "Show this place")
    for field, value in change.items():
        if isinstance(value, dict):  # dishes
            for dish, fields in value.items():
                says += [f"{dish}: {_describe_field(one, new)}" for one, new in fields.items()]
        else:
            says.append(_describe_field(field, value))
    if not says and item.get("kind") == Kind.PAIR:
        says.append(f"Two dishes: {' and '.join(item['dishes'])}")
    if not says and item.get("kind") == Kind.NO_MENU:
        says.append("There is no menu online")
    return says


def _describe_field(field: str, value: Any) -> str:
    if field == "hide":
        return "hidden" if value else "shown"
    if field == "same_as":
        return f"the same dish as {value}"
    words = field.removeprefix("menu.").removesuffix(".answer").replace(".", " ")
    words = words.replace("_", " ").replace("website", "menu link")
    return f"{words}: {value}"


def make_server(screen: Screen, port: int = PORT) -> ThreadingHTTPServer:
    actions: dict[str, Callable[..., None]] = {
        "answer": screen.answer, "undo": screen.undo, "correct": screen.correct,
    }  # fmt: skip
    lock = Lock()  # one request at a time, so that two answers cannot overwrite each other

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            address = urlparse(self.path)
            if not self._is_from_here():
                return
            if address.path == "/":
                self._send(200, "text/html; charset=utf-8", PAGE.read_bytes())
            elif address.path == f"{REVIEW_SCREEN}state":
                self._reply(screen.state)
            elif address.path == f"{REVIEW_SCREEN}place":
                place_id = parse_qs(address.query).get("id", [""])[0]
                self._reply(lambda: screen.place(place_id))
            elif photo := screen.photo(address.path.removeprefix(f"{REVIEW_SCREEN}photo/")):
                self._send(200, "image/jpeg", photo)
            else:
                self._send(404, "text/plain", b"Not found")

        def do_POST(self) -> None:
            if not self._is_from_here():
                return
            action = actions.get(self.path.removeprefix(REVIEW_SCREEN))
            size = int(self.headers.get("Content-Length") or 0)
            if not action or size > MOST_BYTES:
                return self._send(404, "text/plain", b"Not found")
            asked = json.loads(self.rfile.read(size))

            def act() -> dict[str, Any]:
                action(**asked)
                return screen.state()

            self._reply(act)

        def _is_from_here(self) -> bool:
            """Refuses other websites, which could otherwise send answers through the browser."""
            here = f"{HOST}:{server.server_port}"
            origin = self.headers.get("Origin")
            if self.headers.get("Host") == here and origin in (None, f"http://{here}"):
                return True
            self._send(403, "text/plain", b"Open this page at its own address")
            return False

        def _reply(self, act: Callable[[], dict[str, Any]]) -> None:
            try:
                with lock:
                    status, answer = 200, act()
            except (Refused, SystemExit) as error:  # such as a mistake typed in overrides.yaml
                status, answer = 400, {"error": str(error)}
            body = json.dumps(answer, ensure_ascii=False).encode()
            self._send(status, "application/json; charset=utf-8", body)

        def _send(self, status: int, kind: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: Any) -> None:
            pass

    server = ThreadingHTTPServer((HOST, port), Handler)
    return server


def main() -> None:
    database = ROOT / "data" / "nettworth.sqlite"
    if not database.exists():
        sys.exit("There is no data to review yet. Run `make refresh` first.")
    areas = load_areas(ROOT / "areas.yaml")
    settings = Settings(
        database=database,
        trial=load_trial(ROOT / "trial_places.yaml"),
        centres={one.name: one.postal_code for one in areas.hawker_centres},
        rules=load_cuisine_rules(ROOT / "cuisines.yaml"),
        rates=load_rates(ROOT / "charges.yaml"),
        overrides=OVERRIDES,
        output=OUTPUT,
        kept=KEPT,
        photos=(RAW, FOLDER),
        run=FOLDER,
        trains=TrainReview(BY_HAND, TRANSFERS, NETWORK, TIMES, STATIONS),
    )
    try:
        server = make_server(Screen(settings))
    except OSError:
        sys.exit(f"Port {PORT} is in use. Is `make review` already open in another window?")
    address = f"http://{HOST}:{PORT}/"
    print(f"Review screen: {address}\nEvery answer is saved at once. Press Ctrl-C to stop.")
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Run `make deploy` to put your answers online.")


if __name__ == "__main__":
    main()
