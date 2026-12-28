"""What `make review` asks the owner: the things the app could not settle by itself (spec story 14).

Items are worked out from SQLite each time, never stored. An answer is an entry in
`overrides.yaml` with an `item`, which says what was asked and what the data was then. If the data
changes later, the answer still applies, but the item is listed again.
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import StrEnum
from hashlib import sha256
from pathlib import Path
from typing import Any

from nettworth.aircon import Aircon
from nettworth.cuisines import CuisineRules
from nettworth.label_store import LabelStore
from nettworth.listings import Listing
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import (
    Charges,
    Dish,
    Menu,
    PhotoReading,
    Rates,
    choose_photos,
    same_dish,
    unstated_charges,
    with_charges,
)
from nettworth.override_file import same_item
from nettworth.overrides import Overrides, load_entries
from nettworth.place_facts import found_cuisines, maps_link, menu_updated
from nettworth.place_type import place_type
from nettworth.reviews import ReviewStore
from nettworth.store import ListingStore


class Kind(StrEnum):
    """In the order they are listed."""

    CHARGES = "charges"
    HIDDEN = "hidden"
    PAIR = "two names"
    NO_MENU = "no menu"
    CUISINE = "no cuisine"
    AIRCON = "unknown aircon"


class State(StrEnum):
    WAITING = "waiting"
    CHANGED = "changed"  # answered, but the data is different now
    ANSWERED = "answered"
    ASIDE = "set aside"  # the owner hid the place, so this waits until they show it again


@dataclass(frozen=True)
class Evidence:
    """Something to look at. An item about two dishes has one for each."""

    title: str
    facts: tuple[tuple[str, str], ...] = ()
    links: tuple[tuple[str, str], ...] = ()  # words and address
    photos: tuple[str, ...] = ()  # IDs


@dataclass(frozen=True)
class Item:
    kind: Kind
    place_id: str
    place: str
    evidence: tuple[Evidence, ...]
    collected: str  # when the data was collected
    mark: str  # changes if the data that the answer depends on does
    state: State = State.WAITING
    answer: Mapping[str, Any] | None = None  # the entry in overrides.yaml, if there is one
    dishes: tuple[str, ...] = ()  # for two names: the repeat, then the name the AI would keep

    @property
    def is_listed(self) -> bool:
        return self.state in (State.WAITING, State.CHANGED)

    @property
    def record(self) -> dict[str, Any]:
        """What an answer stores to say what it answers."""
        dishes = {"dishes": list(self.dishes)} if self.dishes else {}
        return {"kind": str(self.kind), **dishes, "data": self.collected, "mark": self.mark}


def find_items(
    trial: Mapping[str, str | None],
    centres: Mapping[str, str],  # each hawker centre's postal code
    database: Path,
    rules: CuisineRules,
    rates: Rates,
    overrides: Path,
) -> list[Item]:
    """Every item that waits for the owner or has an answer, by kind and then place name.

    They are about the places of the last refresh, or the trial places if there has been none.
    """
    listings = {one.place_id: one for one in ListingStore(database).all()}
    places, failed = ListingStore(database).published()
    corrections = Overrides(overrides)
    finder = _Finder(listings, centres, failed, database, rules, rates, corrections)
    answers: dict[str, list[Any]] = {}
    for entry in load_entries(overrides):
        answers.setdefault(entry["place_id"], []).append(entry)

    found = []
    for place_id, centre in (places or trial).items():
        listing = listings.get(place_id)
        if not listing or listing.closed:
            continue
        for item, unsettled in finder.items(listing, centre):
            if decided := _decide(item, unsettled, answers.get(place_id, []), corrections):
                found.append(decided)
    order = list(Kind)
    return sorted(found, key=lambda one: (order.index(one.kind), one.place.casefold()))


def last_collected(items_of: Iterable[str], database: Path) -> str:
    """The newest date that any data of these places was collected, or "" if there is none."""
    ids, reviews, menus = set(items_of), ReviewStore(database), MenuStore(database)
    dates = [one.collected for one in ListingStore(database).all() if one.place_id in ids]
    for one in ids:
        saved = menus.menu(one)
        dates += [reviews.collected(one) or "", saved.updated if saved else ""]
    return max(dates, default="")


def needed_photos(items: Iterable[Item]) -> set[str]:
    """The IDs of the photos that items not yet answered need, even if they are set aside."""
    left = [item for item in items if item.state is not State.ANSWERED]
    return {photo for item in left for one in item.evidence for photo in one.photos}


def summary(items: Sequence[Item]) -> str:
    """One line for the end of a command."""
    listed = [one for one in items if one.is_listed]
    if not listed:
        return "Nothing waits for your answer in `make review`."
    count = "1 item waits" if len(listed) == 1 else f"{len(listed)} items wait"
    return f"{count} for your answer. Run `make review`."


def _decide(
    item: Item, unsettled: bool, answers: Sequence[Any], corrections: Overrides
) -> Item | None:
    """The item with its answer, or None if there is nothing to ask and nothing was answered."""
    aside = item.kind is not Kind.HIDDEN and corrections.hides(item.place_id)
    for entry in answers:
        asked = entry.get("item")
        if same_item(asked, item.record):
            same = asked.get("mark") == item.mark
            changed = State.ASIDE if aside else State.CHANGED
            return replace(item, state=State.ANSWERED if same else changed, answer=entry)
    if not unsettled or _corrected_by_hand(item, corrections):
        return None
    return replace(item, state=State.ASIDE) if aside else item


def _corrected_by_hand(item: Item, corrections: Overrides) -> bool:
    """Whether the owner has settled this without answering the item, so it need not be asked."""
    place_id, changes = item.place_id, corrections.changes(item.place_id)
    match item.kind:
        case Kind.CHARGES:
            return "menu.charges" in changes
        case Kind.HIDDEN:
            return corrections.hides(place_id) or corrections.shows(place_id)
        case Kind.PAIR:
            names = set(map(same_dish, item.dishes))
            return any(
                same_dish(name) in names
                and (
                    "nett_price" in change
                    or change.get("hide")
                    or same_dish(change.get("same_as", "")) in names
                )
                for name, change in changes.get("menu.dishes", {}).items()
            )
        case Kind.NO_MENU:
            return "menu.website" in changes
        case Kind.CUISINE:
            return "cuisines" in changes
        case Kind.AIRCON:
            return "aircon.answer" in changes


@dataclass(frozen=True)
class _Finder:
    """Works out what could be asked about a place."""

    listings: Mapping[str, Listing]
    centres: Mapping[str, str]
    failed: Mapping[str, str]  # why the last refresh's checks hid a place
    database: Path
    rules: CuisineRules
    rates: Rates
    corrections: Overrides

    def items(self, listing: Listing, centre: str | None) -> list[tuple[Item, bool]]:
        """Each thing that could be asked, and whether the app is unsure about it now."""
        menus = MenuStore(self.database)
        saved = menus.menu(listing.place_id)
        collected = ReviewStore(self.database).collected(listing.place_id)
        updated = menu_updated(saved, collected) if saved else ""
        found = [self._hidden(listing, centre), self._cuisine(listing, saved, updated, menus)]
        found += self._aircon(listing, collected or listing.collected)
        if saved:
            found.append(self._no_menu(listing, saved.menu, updated))
        if saved and saved.menu:
            its_type = self.corrections.changes(listing.place_id).get(
                "place_type", place_type(listing, centre)
            )
            charges = saved.menu.charges
            if charges in (Charges.ASSUMED_NETT, Charges.ESTIMATED):
                charges = unstated_charges(its_type)
            sources = _Sources(listing.place_id, saved.menu, menus)
            found.append(self._charges(listing, saved.menu, charges, updated, sources))
            found += self._pairs(listing, saved.menu, charges, updated, sources, menus)
        return found

    def _hidden(self, listing: Listing, centre: str | None) -> tuple[Item, bool]:
        why = self.failed.get(listing.place_id)
        facts = [
            ("Hidden because", why or "Not hidden: it now passes the checks"),
            ("Address on Google", listing.address or "none"),
            ("Postal code on Google", listing.postal_code or "none"),
        ]
        if centre and centre in self.centres:
            facts.append((f"Postal code of {centre}", self.centres[centre]))
        evidence = Evidence("", tuple(facts), (_maps(listing),))
        mark = _mark(why, listing.address, listing.postal_code)
        return self._item(Kind.HIDDEN, listing, (evidence,), listing.collected, mark), bool(why)

    def _cuisine(
        self, listing: Listing, saved: PlaceMenu | None, updated: str, menus: MenuStore
    ) -> tuple[Item, bool]:
        labels = LabelStore(self.database)
        reviews = ReviewStore(self.database)
        found = found_cuisines(listing, reviews, labels, menus, self.rules).labels
        dishes = sorted({one.name for one in saved.menu.dishes}) if saved and saved.menu else []
        facts = [("Dishes", ", ".join(dishes) or "No menu found")]
        if found:
            facts.insert(0, ("Found since", ", ".join(found)))
        evidence = Evidence("", tuple(facts), (_maps(listing),))
        date = updated if dishes else listing.collected
        return (
            self._item(Kind.CUISINE, listing, (evidence,), date, _mark(found, dishes)),
            not found,
        )

    def _aircon(self, listing: Listing, collected: str) -> list[tuple[Item, bool]]:
        """Nothing to ask if nobody has worked it out. `make places` names those places instead."""
        stored = LabelStore(self.database).answer(listing.place_id)
        if not stored:
            return []
        found, _ = stored
        unknown = found.answer is Aircon.UNKNOWN
        counts = [(found.reviews, "review"), (found.photos, "photo")]
        pieces = " and ".join(f"{n} {what}{'s' * (n > 1)}" for n, what in counts if n)
        if unknown:
            fact = ("Reviews and photos", f"{pieces} disagree" if pieces else "None of them says")
        else:
            basis = f"from {pieces}" if pieces else "usual for its building"
            fact = ("Found since", f"{found.answer}, {basis}")
        evidence = Evidence("", (fact,), (_maps(listing),))
        # More evidence that settles nothing is no reason to ask again, so it is not in the mark.
        mark = _mark(found.answer)
        return [(self._item(Kind.AIRCON, listing, (evidence,), collected, mark), unknown)]

    def _no_menu(self, listing: Listing, menu: Menu | None, updated: str) -> tuple[Item, bool]:
        given = self.corrections.changes(listing.place_id).get("menu.website")
        # A menu from a link the owner gave, now or before, is their answer at work, not newer data.
        by_itself = (None, listing.website)
        elsewhere = menu is not None and menu.website in by_itself and menu.website != given
        links = [_maps(listing)]
        if listing.website:
            links.append(("Website", listing.website))
        facts = (("Found since", "A menu with prices"),) if elsewhere else ()
        evidence = Evidence("", facts, tuple(links))
        mark = _mark(listing.website, elsewhere)
        return self._item(Kind.NO_MENU, listing, (evidence,), updated, mark), menu is None

    def _charges(
        self, listing: Listing, menu: Menu, charges: Charges, updated: str, sources: "_Sources"
    ) -> tuple[Item, bool]:
        unsure = charges is Charges.ESTIMATED
        shown = "Both charges added, marked est." if unsure else f"{charges}, by what it found"
        evidence = Evidence(
            "",
            (("What the app does by itself", shown),),
            sources.links(menu.dishes),
            sources.photos(menu.dishes),
        )
        prices = [[one.name, str(one.printed)] for one in menu.dishes]
        mark = _mark(menu.charges, menu.photo_posted, menu.website, prices)
        return self._item(Kind.CHARGES, listing, (evidence,), updated, mark), unsure

    def _pairs(
        self,
        listing: Listing,
        menu: Menu,
        charges: Charges,
        updated: str,
        sources: "_Sources",
        menus: MenuStore,
    ) -> list[tuple[Item, bool]]:
        """Names the AI says are one dish, which were not joined because their prices differ."""
        charges = self.corrections.changes(listing.place_id).get("menu.charges", charges)
        if charges is not menu.charges:
            menu = with_charges(menu, charges, self.rates)
        dishes = {one.name: one for one in menu.dishes}
        found = []
        for repeat, chosen in menus.names(listing.place_id)[1].items():
            if repeat not in dishes or chosen not in dishes:
                continue
            two = (dishes[repeat], dishes[chosen])
            evidence = tuple(
                Evidence(
                    one.name,
                    (("On the menu", _dollars(one.printed)), ("Nett", _dollars(one.nett))),
                    sources.links((one,)),
                    sources.photos((one,)),
                )
                for one in two
            )
            mark = _mark([[one.name, str(one.printed)] for one in two])
            item = self._item(Kind.PAIR, listing, evidence, updated, mark, (repeat, chosen))
            found.append((item, True))
        return found

    def _item(
        self,
        kind: Kind,
        listing: Listing,
        evidence: tuple[Evidence, ...],
        collected: str,
        mark: str,
        dishes: tuple[str, ...] = (),
    ) -> Item:
        name = self.corrections.changes(listing.place_id).get("name") or listing.name
        return Item(kind, listing.place_id, name, evidence, collected, mark, dishes=dishes)


@dataclass(frozen=True)
class _Sources:
    """The photos and pages that a menu came from."""

    place_id: str
    menu: Menu
    menus: MenuStore

    def photos(self, dishes: Sequence[Dish]) -> tuple[str, ...]:
        """The photos used for the menu that show any of these dishes at its price."""
        if self.menu.website:
            return ()
        read = self.menus.photos_read(self.place_id)
        _, used = choose_photos([(posted, reading) for _, posted, reading in read])
        ids = set(map(id, used))
        return tuple(
            photo for photo, _, reading in read if id(reading) in ids and _shows(reading, dishes)
        )

    def links(self, dishes: Sequence[Dish]) -> tuple[tuple[str, str], ...]:
        if not self.menu.website:
            return ()
        pages = self.menus.page_links(self.place_id)
        shown = [url for url, reading in pages if _shows(reading, dishes)]
        if len(shown) < 2:
            return (("Menu page", shown[0] if shown else self.menu.website),)
        return tuple((f"Menu page {number}", url) for number, url in enumerate(shown, 1))


def _shows(reading: PhotoReading, dishes: Sequence[Dish]) -> bool:
    wanted = {(same_dish(one.name), one.printed) for one in dishes}
    return any((same_dish(item.name), item.price) in wanted for item in reading.items)


def _maps(listing: Listing) -> tuple[str, str]:
    return ("Google Maps", maps_link(listing))


def _dollars(amount: Decimal) -> str:
    return f"${amount:.2f}"


def _mark(*data: Any) -> str:
    return sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()[:12]

