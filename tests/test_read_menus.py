"""Seam 15: a whole `make menus` run, with the AI replaced by set answers for each photo."""

import json
import re
import sqlite3
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from pathlib import Path
from threading import Lock
from typing import Any

import pytest

from nettworth.ai import AIError, Model
from nettworth.dish_names import find_menu_repeats
from nettworth.menu_store import MenuStore
from nettworth.menus import Kind, Rates
from nettworth.online_menu import Fetched
from nettworth.place_type import PlaceType
from nettworth.raw import save_reviews
from nettworth.read_menus import MenuPlace, read_menus
from nettworth.reviews import Photo, Review

RATES = Rates(Decimal("0.10"), Decimal("0.09"))
NOTHING: dict[str, Any] = {
    "items": [], "charges": "nothing", "service_charge_percent": None, "promotion": False,
}  # fmt: skip


def item(name: str, price: float, kind: str = "Main", kinds: tuple[str, ...] = ()) -> Any:
    return {"name": name, "type": kind, "kinds": list(kinds), "price": price}


MENU = {
    **NOTHING,
    "items": [
        item("Laksa", 10), item("Satay", 8.5), item("Mee Siam", 6),
        item("Iced Matcha", 5, "Drink", ("matcha",)), item("Chendol", 4, "Dessert"),
    ],
}  # fmt: skip


class FakeAI:
    """Answers by photo ID. Photos it does not know show no menu. Can run out of calls."""

    def __init__(self, answers: Mapping[str, Any], calls_left: int = 99) -> None:
        self.answers, self.calls_left = answers, calls_left
        self.read: list[str] = []
        self.lock = Lock()

    def __call__(self, instructions: str, photo: Path, schema: Mapping[str, Any]) -> Any:
        with self.lock:
            if not self.calls_left:
                raise AIError("You've hit your session limit · resets 3pm")
            self.calls_left -= 1
            self.read.append(photo.stem)
        if photo.suffix == ".pdf":  # website files are named by a hash, so look at the content
            return self.answers.get(photo.read_bytes().decode(), NOTHING)
        return self.answers.get(photo.stem, NOTHING)


class FakeChecker:
    """Says every photo shows a price, except these."""

    def __init__(self, *without: str) -> None:
        self.without = without
        self.checked: list[str] = []

    def __call__(self, instructions: str, photo: Path, schema: Mapping[str, Any]) -> Any:
        self.checked.append(photo.stem)
        return {"prices": photo.stem not in self.without}


class FakeMerger:
    """Finds these repeated names, each given as (name to use, the names that are the same)."""

    def __init__(self, *groups: tuple[str, list[str]]) -> None:
        self.groups = [{"name": name, "same": same} for name, same in groups]
        self.asked: list[list[str]] = []

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        self.asked.append(json.loads(text))
        return {"groups": self.groups}


def no_web(url: str) -> Fetched | None:
    raise AssertionError(f"{url} should not have been opened")


SITE = "https://cafe.example"


def website(menu: bytes = b"%PDF menu", refuses: bool = False) -> Any:
    """A web with one website, whose home page links to a PDF menu."""

    def fetch(url: str) -> Fetched | None:
        if refuses:
            return None
        if url.endswith(".pdf"):
            return Fetched(url, "application/pdf", menu)
        return Fetched(url, "text/html", b'<a href="/menu.pdf">Menu</a>')

    return fetch


def models(
    checker: FakeChecker, reader: FakeAI, namer: FakeMerger, version: str = "small"
) -> tuple[Model, Model, Model]:
    """Each is only ever asked in one way."""

    def never(*asked: Any) -> Any:
        raise AssertionError("asked the wrong model")

    return Model(never, checker, "tiny"), Model(never, reader, version), Model(namer, never, "names")


def run(
    folder: Path,
    ai: FakeAI,
    *photo_ids: str,
    model: str = "small",
    web: Any = None,
    its_type: PlaceType = PlaceType.CAFE,
    posted: str | None = "2026-12-01",
    today: date = date(2026, 12, 23),
    merger: FakeMerger | None = None,
    checker: FakeChecker | None = None,
    menu_link: str = "",
) -> MenuStore:
    """Read the photos of one place, a cafe unless given, plus a hawker place that has none."""
    raw = folder / "raw"
    (raw / "photos").mkdir(parents=True, exist_ok=True)
    photos = tuple(Photo(photo_id, posted, "link") for photo_id in photo_ids)
    for photo_id in photo_ids:
        (raw / "photos" / f"{photo_id}.jpg").write_bytes(b"jpeg")
    save_reviews([Review("r", "cafe", "2026-12-01", 4, "", "", None, photos)], raw, "cafe")
    store = MenuStore(folder / "test.sqlite")
    places = [
        MenuPlace("cafe", "Test Cafe", its_type, "", SITE if web else "", menu_link),
        MenuPlace("stall", "Test Stall", PlaceType.HAWKER, "", ""),
    ]
    names_ai = merger or FakeMerger()
    check = checker or FakeChecker()
    fetch = web or no_web
    read_menus(places, *models(check, ai, names_ai, model), fetch, RATES, store, raw, today)
    return store


def test_prints_each_menu_and_how_many_are_readable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeAI({"menu": MENU}), "menu", "cake")
    printed = capsys.readouterr().out
    assert "2 AI calls" in printed
    assert "$11.99 est." in printed and "Laksa" in printed
    assert "Under $10 est." in printed and "From menu" in printed  # 8.17 with charges
    assert "Test Stall" in printed and "No menu found" in printed
    assert "1 of 2 places have a readable menu" in printed


def test_stores_every_dish_and_the_spend(tmp_path: Path) -> None:
    saved = run(tmp_path, FakeAI({"menu": MENU}), "menu").menu("cafe")
    assert saved and saved.menu and saved.spend
    laksa, *_, matcha, chendol = saved.menu.dishes
    assert (laksa.printed, laksa.nett, laksa.nett_without_charges) == (
        Decimal("10.00"), Decimal("11.99"), Decimal("10.00"),
    )  # fmt: skip
    assert matcha.kinds == (Kind.MATCHA,)
    assert chendol.kinds == (Kind.DESSERT,)  # every dessert is marked, even if the AI does not
    assert (saved.spend.exact, saved.spend.band) == (Decimal("9.79"), "Under $10")
    assert (saved.place_type, saved.updated) == (PlaceType.CAFE, "2026-12-23")


def test_a_place_with_no_menu_is_stored_as_having_none(tmp_path: Path) -> None:
    saved = run(tmp_path, FakeAI({})).menu("stall")
    assert saved and saved.menu is None and saved.spend is None


def test_stopping_at_the_limit_keeps_readings_and_does_not_repeat_them(tmp_path: Path) -> None:
    photos = [f"p{n}" for n in range(12)]
    first, second = FakeAI({}, calls_left=5), FakeAI({"p11": MENU})
    with pytest.raises(AIError, match="resets 3pm"):
        run(tmp_path, first, *photos)
    run(tmp_path, second, *photos)
    assert (len(first.read), len(second.read)) == (5, 7)
    assert sorted(first.read + second.read) == sorted(photos)


def test_only_photos_that_show_a_price_are_read(tmp_path: Path) -> None:
    ai, checker = FakeAI({"menu": MENU}), FakeChecker("cake", "noodles")
    saved = run(tmp_path, ai, "menu", "cake", "noodles", checker=checker).menu("cafe")
    assert sorted(checker.checked) == ["cake", "menu", "noodles"]
    assert ai.read == ["menu"]
    assert saved and saved.menu


def test_a_photo_is_checked_once_even_if_the_reading_stops(tmp_path: Path) -> None:
    first, second = FakeChecker("cake"), FakeChecker()
    with pytest.raises(AIError):
        run(tmp_path, FakeAI({}, calls_left=0), "menu", "cake", checker=first)
    run(tmp_path, ai := FakeAI({}), "menu", "cake", checker=second)
    assert (second.checked, ai.read) == ([], ["menu"])


def test_a_photo_already_read_is_not_checked(tmp_path: Path) -> None:
    """The trial's photos were all read before there was a check."""
    run(tmp_path, FakeAI({}), "menu")
    with sqlite3.connect(tmp_path / "test.sqlite") as db:
        db.execute("DELETE FROM photo_prices")
    run(tmp_path, FakeAI({}), "menu", checker=(checker := FakeChecker()))
    assert checker.checked == []


def test_changing_the_model_reads_photos_again(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({}), "menu")
    ai = FakeAI({"menu": MENU})
    store = run(tmp_path, ai, "menu", model="stronger")
    assert ai.read == ["menu"]
    saved = store.menu("cafe")
    assert saved and saved.menu


def test_menus_survive_after_the_photos_are_deleted(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"menu": MENU}), "menu")
    (tmp_path / "raw" / "photos" / "menu.jpg").unlink()
    (tmp_path / "raw" / "reviews" / "cafe.jsonl").unlink()
    ai = FakeAI({})
    store = MenuStore(tmp_path / "test.sqlite")
    cafe = MenuPlace("cafe", "Test Cafe", PlaceType.CAFE, "", "")
    raw, later = tmp_path / "raw", date(2027, 1, 5)
    names, check = FakeMerger(), FakeChecker()
    read_menus([cafe], *models(check, ai, names), no_web, RATES, store, raw, later)
    saved = store.menu("cafe")
    assert ai.read == [] and saved and saved.menu and len(saved.menu.dishes) == 5


@pytest.mark.parametrize("price", [0, -5])
def test_an_item_without_a_real_price_is_left_out(tmp_path: Path, price: float) -> None:
    answer = {**MENU, "items": [*MENU["items"], item("Free Water", price, "Drink")]}
    saved = run(tmp_path, FakeAI({"menu": answer}), "menu").menu("cafe")
    assert saved and saved.menu
    assert "Free Water" not in json.dumps([dish.name for dish in saved.menu.dishes])


def test_a_place_with_no_menu_photo_uses_its_website(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    saved = run(tmp_path, FakeAI({"%PDF menu": MENU}), "cake", web=website()).menu("cafe")
    assert saved and saved.menu and saved.menu.website == SITE
    assert len(saved.menu.dishes) == 5
    printed = capsys.readouterr().out
    assert f"From {SITE}" in printed
    assert "1 of 2 places have a readable menu (0 from photos, 1 from websites)" in printed


@pytest.mark.parametrize("its_type", [PlaceType.HAWKER, PlaceType.CAFE])
def test_the_owners_link_to_a_menu_is_read_instead_of_the_website_or_photos(
    tmp_path: Path, its_type: PlaceType
) -> None:
    menu_link = "https://menus.example/eat.pdf"
    opened = []

    def fetch(url: str) -> Fetched | None:
        opened.append(url)
        return Fetched(url, "application/pdf", b"%PDF menu")

    ai = FakeAI({"menu": board(5), "%PDF menu": MENU})
    store = run(tmp_path, ai, "menu", web=fetch, its_type=its_type, menu_link=menu_link)
    saved = store.menu("cafe")
    assert saved and saved.menu and saved.menu.website == menu_link
    assert opened == [menu_link]


def test_prices_from_an_old_link_are_not_said_to_be_from_a_new_one(tmp_path: Path) -> None:
    ai = FakeAI({"%PDF menu": MENU})
    run(tmp_path, ai, web=website(), menu_link=f"{SITE}/a.pdf")
    saved = run(tmp_path, ai, web=website(refuses=True), menu_link=f"{SITE}/b.pdf").menu("cafe")
    assert saved and saved.menu is None
    # But a link that worked before may only be slow.
    run(tmp_path, ai, web=website(), menu_link=f"{SITE}/a.pdf")
    saved = run(tmp_path, ai, web=website(refuses=True), menu_link=f"{SITE}/a.pdf").menu("cafe")
    assert saved and saved.menu and saved.menu.website == f"{SITE}/a.pdf"


def board(dishes: int) -> dict[str, Any]:
    """A menu photo with the first few dishes of MENU_OF_10."""
    return {**NOTHING, "items": MENU_OF_10["items"][:dishes]}


MENU_OF_10 = {**NOTHING, "items": [item(f"{letter * 4} rice", 10) for letter in "abcdefghij"]}


@pytest.mark.parametrize("its_type", [PlaceType.CAFE, PlaceType.BAR])
@pytest.mark.parametrize(("on_photo", "expected"), [(5, SITE), (6, None)])
def test_a_cafe_or_bar_uses_a_website_with_twice_the_dishes_of_its_photos(
    tmp_path: Path, its_type: PlaceType, on_photo: int, expected: str | None
) -> None:
    ai = FakeAI({"menu": board(on_photo), "%PDF menu": MENU_OF_10})
    saved = run(tmp_path, ai, "menu", web=website(), its_type=its_type).menu("cafe")
    assert saved and saved.menu and saved.menu.website == expected
    assert len(saved.menu.dishes) == (10 if expected else on_photo)


def test_a_hawker_stall_with_a_menu_photo_never_opens_its_website(tmp_path: Path) -> None:
    def fetch(url: str) -> Fetched | None:
        raise AssertionError(f"{url} should not have been opened")

    ai = FakeAI({"menu": board(5)})
    saved = run(tmp_path, ai, "menu", web=fetch, its_type=PlaceType.HAWKER).menu("cafe")
    assert saved and saved.menu and saved.menu.website is None


def test_an_unchanged_website_is_not_read_again_and_a_changed_one_is(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"%PDF menu": MENU}), web=website())
    second = FakeAI({})
    run(tmp_path, second, web=website())
    assert second.read == []
    new = {**MENU, "items": MENU["items"][:3]}
    saved = run(tmp_path, FakeAI({"%PDF new": new}), web=website(b"%PDF new")).menu("cafe")
    assert saved and saved.menu and len(saved.menu.dishes) == 3


def test_a_website_that_stops_answering_keeps_its_last_menu(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"%PDF menu": MENU}), web=website())
    saved = run(tmp_path, FakeAI({}), web=website(refuses=True)).menu("cafe")
    assert saved and saved.menu and len(saved.menu.dishes) == 5


def test_a_website_menu_is_as_old_as_the_last_time_its_pages_opened(tmp_path: Path) -> None:
    def updated(day: date, ai: FakeAI, web: Any) -> str:
        saved = run(tmp_path, ai, web=web, today=day).menu("cafe")
        assert saved and saved.menu and saved.menu.website
        return saved.updated

    assert updated(date(2026, 12, 23), FakeAI({"%PDF menu": MENU}), website()) == "2026-12-23"
    assert updated(date(2027, 1, 5), FakeAI({}), website()) == "2027-01-05"  # opened, unchanged
    assert updated(date(2027, 3, 10), FakeAI({}), website(refuses=True)) == "2027-01-05"


def described(name: str, price: float, description: str | None) -> Any:
    return {**item(name, price), "description": description}


def test_a_dish_keeps_its_description_from_any_photo_that_has_one(tmp_path: Path) -> None:
    items = [described("Laksa", 10, None), described("Satay", 8, ""), described("Pie", 6, "Beef")]
    older = [described("Laksa", 9, "Prawns in spicy coconut broth")]
    answers = {"new": {**NOTHING, "items": items}, "old": {**NOTHING, "items": older}}
    store = run(tmp_path, FakeAI(answers), "new", "old")
    saved = store.menu("cafe")
    assert saved and saved.menu
    assert {dish.name: dish.description for dish in saved.menu.dishes} == {
        "Laksa": "Prawns in spicy coconut broth",
        "Satay": None,
        "Pie": "Beef",
    }


TWICE = {
    **NOTHING,
    "items": [
        described("Pie (Ala Carte)", 7, None), described("Pie (A La Carte)", 7, "Beef"),
        described("Tart", 2.5, None), described("Tarte", 2.6, None), described("Laksa", 10, None),
    ],
}  # fmt: skip


def test_two_names_for_one_dish_are_joined_only_if_the_price_is_the_same(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    merger = FakeMerger(
        ("Pie (Ala Carte)", ["Pie (Ala Carte)", "Pie (A La Carte)"]), ("Tart", ["Tart", "Tarte"])
    )
    saved = run(tmp_path, FakeAI({"menu": TWICE}), "menu", merger=merger).menu("cafe")
    assert saved and saved.menu and saved.spend
    assert [(dish.name, dish.description) for dish in saved.menu.dishes] == [
        ("Pie (Ala Carte)", "Beef"), ("Tart", None), ("Tarte", None), ("Laksa", None),
    ]  # fmt: skip
    assert saved.spend.exact == Decimal("6.63")  # (8.39 + 3.00 + 3.12 + 11.99) / 4 is 6.625
    printed = capsys.readouterr().out
    assert "Pie (A La Carte) is Pie (Ala Carte)" in printed
    assert "Not joined, because the prices differ: Tarte and Tart" in printed


def test_names_the_first_look_missed_are_joined_by_a_second() -> None:
    names = ["Pie (Set)", "Pie (Set with Fries)", "Pie Set", "Tart"]
    looks = {
        4: [{"name": "Pie Set", "same": ["Pie Set", "Pie (Set with Fries)"]}],
        3: [{"name": "Pie (Set)", "same": ["Pie (Set)", "Pie Set"]}],
    }

    def ask(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        return {"groups": looks[len(json.loads(text))]}

    assert find_menu_repeats(names, ask) == {
        "Pie Set": "Pie (Set)",
        "Pie (Set with Fries)": "Pie (Set)",
    }


def test_names_are_only_checked_again_if_they_change(tmp_path: Path) -> None:
    first, second, third = FakeMerger(), FakeMerger(), FakeMerger()
    run(tmp_path, FakeAI({"menu": TWICE}), "menu", merger=first)
    assert [len(names) for names in first.asked] == [5]  # names only, and only of the cafe
    run(tmp_path, FakeAI({"menu": TWICE}), "menu", merger=second)
    assert second.asked == []
    run(tmp_path, FakeAI({"menu": MENU}), "menu", model="other", merger=third)
    assert len(third.asked) == 1


PHOTO = {**NOTHING, "items": [item("Laksa", 99), item("Old Dish", 7), item("Pie", 8)]}
PROMOTION = {**NOTHING, "items": [item("Truffle Set", 38), item("Laksa", 1)], "promotion": True}


def restaurant(folder: Path, answers: Mapping[str, Any], *photos: str, **more: Any) -> MenuStore:
    more = {"web": website(), **more}
    return run(folder, FakeAI(answers), *photos, its_type=PlaceType.RESTAURANT, **more)


def test_a_restaurant_uses_its_website_and_not_photos_of_the_same_menu(tmp_path: Path) -> None:
    saved = restaurant(tmp_path, {"menu": PHOTO, "%PDF menu": MENU}, "menu").menu("cafe")
    assert saved and saved.menu and saved.menu.website == SITE
    assert {dish.name for dish in saved.menu.dishes}.isdisjoint({"Old Dish", "Pie"})
    assert saved.menu.dishes[0].printed == Decimal(10)
    assert saved.menu.promotions == ()


def test_a_restaurant_adds_promotions_from_photos_but_not_to_typical_spend(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    without = restaurant(tmp_path / "a", {"%PDF menu": MENU}).menu("cafe")
    saved = restaurant(tmp_path / "b", {"p": PROMOTION, "%PDF menu": MENU}, "p").menu("cafe")
    assert without and saved and saved.menu
    (truffle,) = saved.menu.promotions  # Laksa is on the main menu, so its price stays
    assert (truffle.dish.name, truffle.dish.nett) == ("Truffle Set", Decimal("45.56"))
    assert saved.spend == without.spend
    assert re.search(r"Promotions:\n +\$45\.56.*Truffle Set", capsys.readouterr().out)


@pytest.mark.parametrize("posted", ["2026-09-01", None])
def test_an_old_or_undated_promotion_is_left_out(tmp_path: Path, posted: str | None) -> None:
    answers = {"p": PROMOTION, "%PDF menu": MENU}
    saved = restaurant(tmp_path, answers, "p", posted=posted).menu("cafe")
    assert saved and saved.menu and saved.menu.promotions == ()


def test_a_restaurant_whose_website_has_no_menu_uses_its_photos(tmp_path: Path) -> None:
    saved = restaurant(tmp_path, {"menu": MENU}, "menu", web=website(refuses=True)).menu("cafe")
    assert saved and saved.menu and saved.menu.website is None
    assert len(saved.menu.dishes) == 5


def test_a_dish_spelled_differently_at_the_same_price_is_not_a_promotion(tmp_path: Path) -> None:
    items = [item("Laska", 10), item("Laksa Set", 15)]
    answers = {"p": {**PROMOTION, "items": items}, "%PDF menu": MENU}
    saved = restaurant(tmp_path, answers, "p").menu("cafe")
    assert saved and saved.menu
    assert [p.dish.name for p in saved.menu.promotions] == ["Laksa Set"]


def test_a_promotion_follows_its_own_note_about_charges(tmp_path: Path) -> None:
    answers = {"p": {**PROMOTION, "charges": "nett"}, "%PDF menu": {**MENU, "charges": "added"}}
    saved = restaurant(tmp_path, answers, "p").menu("cafe")
    assert saved and saved.menu
    assert saved.menu.promotions[0].dish.nett == Decimal(38)
    assert saved.menu.dishes[0].nett == Decimal("11.99")


def test_a_promotion_on_the_website_is_kept_apart_from_the_menu_too(tmp_path: Path) -> None:
    def fetch(url: str) -> Fetched | None:
        if url.endswith(".pdf"):
            content = b"%PDF brunch" if "brunch" in url else b"%PDF menu"
            return Fetched(url, "application/pdf", content)
        return Fetched(url, "text/html", b'<a href="/menu.pdf">Menu</a><a href="/brunch.pdf"></a>')

    answers = {"%PDF menu": MENU, "%PDF brunch": PROMOTION}
    saved = restaurant(tmp_path, answers, web=fetch).menu("cafe")
    assert saved and saved.menu
    assert [p.dish.name for p in saved.menu.promotions] == ["Truffle Set"]
    assert "Truffle Set" not in [dish.name for dish in saved.menu.dishes]


def test_a_poster_that_only_says_plus_plus_uses_the_menus_service_charge(tmp_path: Path) -> None:
    menu = {**MENU, "charges": "added", "service_charge_percent": 5}
    answers = {"p": {**PROMOTION, "charges": "added"}, "%PDF menu": menu}
    saved = restaurant(tmp_path, answers, "p").menu("cafe")
    assert saved and saved.menu
    assert saved.menu.promotions[0].dish.nett == Decimal("43.49")


def dated_website(*files: tuple[str, str, str | None]) -> Any:
    """A web with one website that links to these PDFs, given as (name, content, last changed)."""
    pdfs = {f"{SITE}/{name}.pdf": (content, updated) for name, content, updated in files}
    links = "".join(f'<a href="/{name}.pdf">Menu</a>' for name, _, _ in files)

    def fetch(url: str) -> Fetched | None:
        if url in pdfs:
            content, updated = pdfs[url]
            return Fetched(url, "application/pdf", content.encode(), updated)
        return Fetched(url, "text/html", links.encode())

    return fetch


OLD_MENU = {
    **NOTHING,
    "items": [item("Laksa", 8), item("Satay", 7), item("Mee Siam", 5), item("Gone Dish", 9)],
}


def test_an_old_version_of_the_same_menu_is_dropped_even_if_linked_first(tmp_path: Path) -> None:
    web = dated_website(("old", "%PDF old", "2025-04-22"), ("new", "%PDF new", "2026-12-03"))
    saved = restaurant(tmp_path, {"%PDF old": OLD_MENU, "%PDF new": MENU}, web=web).menu("cafe")
    assert saved and saved.menu
    prices = {dish.name: dish.printed for dish in saved.menu.dishes}
    assert prices["Laksa"] == Decimal(10)
    assert "Gone Dish" not in prices


def test_an_old_page_with_different_dishes_is_kept(tmp_path: Path) -> None:
    drinks = {**NOTHING, "items": [item("Kopi", 2, "Drink"), item("Teh", 2, "Drink")]}
    web = dated_website(("drinks", "%PDF drinks", "2025-04-22"), ("new", "%PDF new", "2026-12-03"))
    saved = restaurant(tmp_path, {"%PDF drinks": drinks, "%PDF new": MENU}, web=web).menu("cafe")
    assert saved and saved.menu and "Kopi" in [dish.name for dish in saved.menu.dishes]


def test_the_newer_page_wins_when_two_recent_pages_disagree(tmp_path: Path) -> None:
    web = dated_website(("a", "%PDF old", "2026-11-01"), ("b", "%PDF new", "2026-12-03"))
    saved = restaurant(tmp_path, {"%PDF old": OLD_MENU, "%PDF new": MENU}, web=web).menu("cafe")
    assert saved and saved.menu
    prices = {dish.name: dish.printed for dish in saved.menu.dishes}
    assert (prices["Laksa"], prices["Gone Dish"]) == (Decimal(10), Decimal(9))


def test_a_page_already_read_still_gets_its_date(tmp_path: Path) -> None:
    answers = {"%PDF old": OLD_MENU, "%PDF new": MENU}
    undated = dated_website(("old", "%PDF old", None), ("new", "%PDF new", None))
    restaurant(tmp_path, answers, web=undated)
    web = dated_website(("old", "%PDF old", "2025-04-22"), ("new", "%PDF new", "2026-12-03"))
    saved = restaurant(tmp_path, {}, web=web).menu("cafe")
    assert saved and saved.menu and saved.menu.dishes[0].printed == Decimal(10)


def test_each_promotion_shows_its_month(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    web = dated_website(("menu", "%PDF menu", "2026-12-03"), ("brunch", "%PDF b", "2026-11-20"))
    brunch = {**PROMOTION, "items": [item("Brunch Set", 68)]}
    answers = {"p": PROMOTION, "%PDF menu": MENU, "%PDF b": brunch}
    saved = restaurant(tmp_path, answers, "p", web=web).menu("cafe")
    assert saved and saved.menu
    assert [(p.dish.name, p.posted) for p in saved.menu.promotions] == [
        ("Truffle Set", "2026-12-01"),
        ("Brunch Set", "2026-11-20"),
    ]
    printed = capsys.readouterr().out
    assert re.search(r"Truffle Set.*\(December 2026\)", printed)
    assert re.search(r"Brunch Set.*\(November 2026\)", printed)


def test_an_old_promotion_page_on_the_website_is_left_out(tmp_path: Path) -> None:
    web = dated_website(("menu", "%PDF menu", "2026-12-03"), ("xmas", "%PDF x", "2026-09-01"))
    saved = restaurant(tmp_path, {"%PDF menu": MENU, "%PDF x": PROMOTION}, web=web).menu("cafe")
    assert saved and saved.menu and saved.menu.promotions == ()


def test_a_menu_page_that_fails_to_open_once_keeps_its_last_reading(tmp_path: Path) -> None:
    run(tmp_path, FakeAI({"%PDF menu": MENU}), web=website())
    front = b'<a href="/menu.pdf">Menu</a><a href="/lunch">Lunch menu: 1, 2, 3</a>'

    def pdf_times_out(url: str) -> Fetched | None:
        if url.endswith(".pdf"):
            return None
        return Fetched(url, "text/html", front + b"<p>1.00 2.00 3.00</p>")

    saved = run(tmp_path, FakeAI({}), web=pdf_times_out).menu("cafe")
    assert saved and saved.menu and len(saved.menu.dishes) == 5


def test_a_long_menu_called_a_promotion_by_mistake_is_still_the_menu(tmp_path: Path) -> None:
    long = {**MENU, "items": [item(f"Dish {n}", 10) for n in range(30)], "promotion": True}
    saved = restaurant(tmp_path, {"%PDF menu": long}).menu("cafe")
    assert saved and saved.menu and len(saved.menu.dishes) == 30
