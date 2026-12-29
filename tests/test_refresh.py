"""Seam: a whole `make refresh` on invented data, with no internet, AI or Apify."""

import gzip
import json
import sqlite3
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from threading import Lock
from typing import Any

import pytest

from nettworth import refresh as module
from nettworth.ai import AIError, Model
from nettworth.aircon import Aircon
from nettworth.apify import ApifyError, RunFailed
from nettworth.areas import Areas, Circle, HawkerCentre
from nettworth.collect_reviews import OverBudget
from nettworth.cuisines import CuisineRules
from nettworth.menus import Rates
from nettworth.onemap import OneMapError, Point
from nettworth.online_menu import Fetched as FetchedPage
from nettworth.public_fields import problems
from nettworth.refresh import Outside, RefreshError, Settings, check_tested, refresh
from nettworth.raw import photo_file
from nettworth.refresh_run import delete_if_old
from nettworth.review_photos import KEPT
from nettworth.reviews import Fetched, Photo, Review, ReviewStore
from nettworth.store import ListingStore
from tests.test_store import row, write

START = date(2027, 1, 4)
HERE = (1.28, 103.85)
AREAS = Areas(
    stations=(Circle("Test MRT", *HERE, radius_m=500),),
    hawker_centres=(HawkerCentre("Test Centre", *HERE, 100, "069111", Aircon.NO),),
    malls=(),
)
STALL, CAFE, BAR = (f"ChIJ{name:_<23}" for name in ("stall", "cafe", "bar"))


def listing(place_id: str, **changes: Any) -> dict[str, Any]:
    kind = {STALL: "Hawker Stall", CAFE: "Cafe", BAR: "Bar"}.get(place_id, "Restaurant")
    return row(
        place_id=place_id,
        title=place_id[4:].strip("_").title(),
        category=kind,
        categories=[kind],
        address="7 Test Rd, Test Centre" if place_id == STALL else "9 Test Rd, #01-01",
        complete_address={"postal_code": "069111" if place_id == STALL else "048616"},
        latitude=HERE[0],
        longtitude=HERE[1],
        review_count=500,
        web_site="",
        open_hours={},
        **changes,
    )


class World:
    """Everything outside this computer, and a count of what a run asks of it."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.settings = Settings(
            database=folder / "test.sqlite",
            raw=folder / "raw",
            output=folder / "public" / "places.json",
            log=folder / "log.txt",
            areas=AREAS,
            overrides=folder / "overrides.yaml",
            kept=folder / "review",
            cuisines=CuisineRules({}, {}, frozenset({"Thai"}), frozenset()),
            rates=Rates(Decimal("0.10"), Decimal("0.09")),
            apify_usd=5,
            ai_calls=1000,
        )
        self.rows = [listing(STALL), listing(CAFE), listing(BAR)]
        self.scrapes = 0
        self.reviews = {one: self.make_reviews(one, 25, START) for one in (STALL, CAFE, BAR)}
        self.started: list[tuple[list[str], int, str | None]] = []
        self.spent = 0.0
        self.fail_finish: Exception | None = None
        self.calls_left = 10_000
        self.asked: list[Any] = []
        self.files: list[tuple[str, str]] = []
        self.lock = Lock()
        self.builds = 0
        self.build_error: Exception | None = None
        self.points = [HERE]
        self.walks = 0
        self.walk_error: Exception | None = None
        self.merchants = [{"name": "Cafe", "address": "#01-01", "postalCode": "048616"}]
        self.list_error: Exception | None = None

    @staticmethod
    def make_reviews(place_id: str, count: int, newest: date, name: str = "r") -> list[Review]:
        """One review a day, newest first. The first two have a photo each, one of a menu."""
        name = f"{name}-{place_id}"
        return [
            Review(
                f"{name}-{n}", place_id, date.fromordinal(newest.toordinal() - n).isoformat(), 4,
                f"Great laksa {name} {n}", "", None,
                (Photo(f"{name}-{'menu' if n else 'food'}", "2027-01-01", "link"),) * (n < 2),
            )
            for n in range(count)
        ]  # fmt: skip

    # Listings

    def collect_listings(self) -> None:
        self.scrapes += 1
        file = write(self.folder / "listings.jsonl", *self.rows)
        ListingStore(self.settings.database).replace_from([file], START)

    # Apify

    def spent_this_month_usd(self) -> float:
        return self.spent

    def start(
        self, place_ids: Sequence[str], per_place: int, max_usd: float, since: str | None = None
    ) -> str:
        self.started.append((list(place_ids), per_place, since))
        return str(len(self.started) - 1)

    def finish(self, run_id: str) -> Fetched:
        if self.fail_finish:
            raise self.fail_finish
        places, per_place, since = self.started[int(run_id)]
        found = [
            review
            for one in places
            for review in [r for r in self.reviews.get(one, []) if r.date >= (since or "")][
                :per_place
            ]
        ]
        return Fetched(found, 0.01)

    # AI

    def ask(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        self._use_call(json.loads(text))
        asked = json.loads(text)
        wanted = schema["properties"]
        if "groups" in wanted:
            return {"groups": []}
        if "cuisines" in wanted:
            return {"cuisines": ["Thai", "Basque"]}
        answer = {
            "freebie": False, "specific_detail": True, "aircon": "Unknown", "vouchers": "Unknown",
            "queues": [], "cuisines": [], "categories": [],
            "dishes": [{"name": "Laksa", "opinion": "positive"}],
        }  # fmt: skip
        reviews = asked["reviews"] if isinstance(asked, dict) else asked
        return {"reviews": [{"number": one["number"], **answer} for one in reviews]}

    def ask_about_file(self, instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        [question, *_] = schema["properties"]
        self._use_call(None)
        with self.lock:
            self.files.append((question, file.stem))
        if question == "prices":
            return {"prices": "menu" in file.stem}
        if question == "aircon":
            return {"aircon": "Unknown"}
        if question == "number":
            return {"number": "#01-23"}
        items: list[dict[str, Any]] = [
            {"name": name, "type": "Main", "kinds": [], "price": 5}
            for name in ("Laksa", "Satay", "Rojak")
        ]
        return {
            "items": items, "charges": "nothing", "service_charge_percent": None,
            "promotion": False,
        }  # fmt: skip

    def _use_call(self, asked: Any) -> None:
        with self.lock:
            if not self.calls_left:
                raise AIError("You've hit your session limit · resets 3pm")
            self.calls_left -= 1
            self.asked.append(asked)

    # The rest

    def fetch(self, url: str) -> FetchedPage | None:
        raise AssertionError("no place here has a website")

    def walk(self, start: Point, end: Point) -> int:
        if self.walk_error:
            raise self.walk_error
        self.walks += 1
        return 240

    def official_list(self) -> bytes:
        if self.list_error:
            raise self.list_error
        return gzip.compress(json.dumps({"locations": self.merchants}).encode())

    def build(self) -> None:
        self.builds += 1
        assert self.settings.output.exists()
        if self.build_error:
            raise self.build_error

    def refresh(self, today: date = START) -> dict[str, dict[str, Any]]:
        model = Model(self.ask, self.ask_about_file, "model-1")
        outside = Outside(
            self.collect_listings, self, lambda link: b"photo", model, model, model, self.fetch,
            lambda postal_code: list(self.points), self.walk, self.official_list, self.build,
        )  # fmt: skip
        refresh(outside, self.settings, today)
        return self.published()

    def published(self) -> dict[str, dict[str, Any]]:
        if not self.settings.output.exists():
            return {}
        places = json.loads(self.settings.output.read_text())["places"]
        return {place["id"]: place for place in places}


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_publishes_every_place_with_everything_found(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    places = world.refresh()
    assert places.keys() == {STALL, CAFE, BAR}
    cafe = places[CAFE]
    assert (cafe["reviews_plus"]["rating"], cafe["reviews_plus"]["order_this"]) == (4.0, ["Laksa"])
    assert [dish["name"] for dish in cafe["menu"]["dishes"]] == ["Laksa", "Satay", "Rojak"]
    assert places[STALL]["unit_number"] == "#01-23"  # its address has none, but its sign does
    assert problems(world.settings.output.parent) == []
    assert places[STALL]["aircon"]["source"] == "Usual for its hawker centre"
    assert world.builds == 1

    printed = capsys.readouterr().out
    assert "3 added:" in printed
    assert "0 changed" in printed and "0 closed" in printed and "0 failed" in printed
    assert "Reviews left out of Reviews+: none" in printed
    assert "New cuisine labels" in printed and "Basque" in printed


def test_every_place_gets_its_nearest_stations_once(world: World) -> None:
    places = world.refresh()
    assert [one["walking_minutes"] for one in places[CAFE]["nearest_stations"]] == [4, 4]
    world.refresh()
    assert world.walks == 2  # all 3 places are at one spot


def test_every_refresh_fetches_the_official_voucher_list_again(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    places = world.refresh()
    assert places[CAFE]["cdc_vouchers"]["answer"] == "On official list"
    assert places[BAR]["cdc_vouchers"]["answer"] == "Not found on official list"

    capsys.readouterr()
    again = date(2027, 1, 5)
    assert world.refresh(again)[CAFE]["cdc_vouchers"]["date"] == "2027-01-05"
    assert "0 changed" in capsys.readouterr().out  # a new date is not a change

    world.merchants[0]["name"] = "Somewhere Else"
    assert world.refresh(again)[CAFE]["cdc_vouchers"]["answer"] == "Not found on official list"


def test_the_last_voucher_list_is_kept_if_the_site_refuses(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.refresh()
    world.list_error = OSError("HTTP Error 403: Forbidden")
    vouchers = world.refresh(date(2027, 1, 5))[CAFE]["cdc_vouchers"]
    assert (vouchers["answer"], vouchers["date"]) == ("On official list", START.isoformat())
    printed = capsys.readouterr().out
    assert "NEEDS ATTENTION: The official voucher list could not be read" in printed
    assert "403" in printed


def test_onemap_failing_stops_before_spending(world: World) -> None:
    world.walk_error = OneMapError("OneMap is down")
    with pytest.raises(OneMapError):
        world.refresh()
    assert (world.started, world.asked, world.published()) == ([], [], {})


def test_prints_the_cost_before_spending(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    world.refresh()
    printed = capsys.readouterr().out
    assert "Apify: about US$0.02" in printed  # 3 places with 60 reviews each
    assert printed.index("AI: at most about") < printed.index("calls done")


@pytest.mark.parametrize("change", ["apify", "ai"])
def test_stops_before_spending_if_over_either_limit(world: World, change: str) -> None:
    if change == "apify":
        world.spent = 4.99
    else:
        object.__setattr__(world.settings, "ai_calls", 5)
    with pytest.raises(OverBudget, match="limit"):
        world.refresh()
    assert (world.started, world.asked, world.published()) == ([], [], {})


def test_only_photos_with_prices_are_read_for_menus(world: World) -> None:
    world.refresh()
    assert all("menu" in photo for question, photo in world.files if question == "items")
    assert sum(question == "items" for question, _ in world.files) == 3


def test_a_run_stopped_by_the_ai_limit_carries_on_without_paying_again(world: World) -> None:
    world.refresh()
    all_calls = len(world.asked)

    stopped = World(world.folder / "stopped")
    stopped.folder.mkdir()
    for calls in (3, 5, 4):
        stopped.calls_left = calls
        with pytest.raises(AIError, match="resets 3pm"):
            stopped.refresh()
        assert stopped.published() == {}
    stopped.calls_left = 10_000
    assert stopped.refresh().keys() == {STALL, CAFE, BAR}
    assert (stopped.scrapes, len(stopped.started)) == (1, 1)
    assert len(stopped.asked) == all_calls


def test_an_apify_run_cut_off_halfway_is_read_again_not_paid_for_again(world: World) -> None:
    world.fail_finish = ApifyError("Could not reach Apify")
    with pytest.raises(ApifyError):
        world.refresh()
    world.fail_finish = None
    world.refresh()
    assert len(world.started) == 1


def test_no_reviews_at_all_from_many_places_stops_the_run(world: World) -> None:
    """Google may be blocking the scraper, and an empty answer must not look like a finished run."""
    world.rows = [listing(f"ChIJ{n:0>23}") for n in range(20)]
    with pytest.raises(ApifyError, match="blocking"):
        world.refresh()
    assert world.published() == {}


def test_an_apify_run_that_failed_is_started_again(world: World) -> None:
    world.fail_finish = RunFailed("The Apify run ended as FAILED")
    with pytest.raises(ApifyError):
        world.refresh()
    world.fail_finish = None
    world.refresh()
    assert len(world.started) == 2


def raw_files(world: World) -> list[str]:
    return [path.name for path in world.settings.raw.rglob("*") if path.is_file()]


def test_raw_data_is_deleted_only_after_a_successful_run(world: World) -> None:
    world.calls_left = 10
    with pytest.raises(AIError):
        world.refresh()
    assert f"{CAFE}.jsonl" in raw_files(world)
    world.calls_left = 10_000
    world.refresh()
    assert raw_files(world) == []


@pytest.mark.parametrize(
    "table", ["labels", "review_topics", "dishes_read", "review_date_night", "photo_aircon"]
)
def test_raw_data_is_kept_and_nothing_published_if_a_label_is_missing(
    world: World, monkeypatch: pytest.MonkeyPatch, table: str
) -> None:
    """Loses one label of each kind just before the check, as a bug in a step might."""
    check = module._unfinished

    def lose_one(*args: Any) -> list[str]:
        with sqlite3.connect(world.settings.database) as db:
            db.execute(f"DELETE FROM {table} WHERE rowid = (SELECT max(rowid) FROM {table})")
        return check(*args)

    monkeypatch.setattr(module, "_unfinished", lose_one)
    with pytest.raises(RefreshError, match="1 (review|photo)s not"):
        world.refresh()
    assert raw_files(world) != [] and world.published() == {}


def test_raw_data_of_an_unfinished_run_is_deleted_after_7_days(world: World) -> None:
    world.calls_left = 10
    with pytest.raises(AIError):
        world.refresh()
    assert not delete_if_old(world.settings.raw, date(2027, 1, 10))
    assert raw_files(world) != []
    assert delete_if_old(world.settings.raw, date(2027, 1, 11))
    assert raw_files(world) == []


LATER = date(2027, 2, 3)


def second_refresh(world: World, change: Callable[[], None] = lambda: None) -> dict[str, Any]:
    world.refresh()
    for one in (STALL, CAFE, BAR):
        new = World.make_reviews(one, 30, LATER, name="new")
        world.reviews[one] = new + world.reviews[one]
    world.started.clear()
    world.asked.clear()
    change()
    return world.refresh(LATER)


def test_a_failed_build_puts_the_old_data_back(world: World) -> None:
    def fail() -> None:
        world.build_error = RefreshError("The app did not build")

    with pytest.raises(RefreshError):
        second_refresh(world, fail)
    assert world.published()[CAFE]["reviews_plus"]["updated"] == START.isoformat()
    assert raw_files(world) != []


def test_an_internal_field_in_the_data_leaves_the_old_data(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def leak() -> None:
        monkeypatch.setattr("nettworth.refresh.problems", lambda folder: ["exact_spend"])

    with pytest.raises(RefreshError, match="must not be public"):
        second_refresh(world, leak)
    assert world.published()[CAFE]["reviews_plus"]["updated"] == START.isoformat()
    assert world.builds == 1


def test_a_drop_of_over_a_fifth_stops_the_run_before_it_spends(world: World) -> None:
    others = [listing(f"ChIJ{n:0>23}") for n in range(7)]
    world.rows += others  # 10 places
    world.reviews |= {one["place_id"]: [] for one in others}
    world.refresh()
    world.rows = world.rows[:8]  # exactly a fifth fewer is allowed
    assert len(world.refresh(LATER)) == 8
    world.started.clear()
    world.rows = world.rows[:6]
    with pytest.raises(RefreshError, match="Only 6 places"):
        world.refresh(date(2027, 3, 3))
    assert (len(world.published()), world.started) == (8, [])
    scrapes = world.scrapes
    world.rows = world.rows + others[4:]
    world.refresh(date(2027, 3, 4))
    assert world.scrapes == scrapes + 1  # it did not carry on with the bad listings


def test_places_short_of_50_counted_reviews_are_topped_up_if_credit_is_left(world: World) -> None:
    second_refresh(world)
    assert [(set(places), count, since) for places, count, since in world.started] == [
        ({STALL, CAFE, BAR}, 100, None)
    ]


def test_places_with_50_counted_reviews_fetch_only_newer_ones(world: World) -> None:
    world.reviews = {one: World.make_reviews(one, 60, START) for one in world.reviews}
    places = second_refresh(world)
    assert [(set(p), since) for p, _, since in world.started] == [
        ({STALL, CAFE, BAR}, "2027-01-03")  # a day before the last refresh
    ]
    assert places[CAFE]["reviews_plus"]["counted"] == 50
    assert places[CAFE]["reviews_plus"]["newest"] == LATER.isoformat()
    read = [one for one in world.asked if isinstance(one, dict)]
    assert {len(one["reviews"]) for one in read} == {30}  # the old ones are not read again
    assert all(one["dish_names"] == ["Laksa"] for one in read)


def test_without_leftover_credit_no_place_is_topped_up(world: World) -> None:
    def spend() -> None:
        world.spent = 4.985  # enough for the new reviews, about 31 a place, and little more

    second_refresh(world, spend)
    assert len(world.started) == 1 and world.started[0][2] == "2027-01-03"


def test_a_place_with_no_new_reviews_keeps_its_old_ones(world: World) -> None:
    world.refresh()
    places = world.refresh(LATER)
    assert places[CAFE]["reviews_plus"]["counted"] == 25
    assert places[CAFE]["reviews_plus"]["updated"] == LATER.isoformat()


def test_reviews_of_a_run_that_was_given_up_are_fetched_and_labelled_by_the_next(
    world: World,
) -> None:
    # Enough reviews that no place gets a top-up, which would fetch them again anyway.
    world.reviews = {one: World.make_reviews(one, 60, START) for one in world.reviews}

    def run_out() -> None:
        world.calls_left = 2

    with pytest.raises(AIError):
        second_refresh(world, run_out)
    world.calls_left = 10_000
    world.refresh(date(2027, 2, 20))  # over 7 days later, so the raw reviews are deleted first
    reviews = ReviewStore(world.settings.database)
    for one in (STALL, CAFE, BAR):
        assert len(reviews.reviews(one)) == len(reviews.labelled(one)) == 90


def test_a_busy_place_that_gives_nothing_new_is_asked_again_from_the_same_date(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.reviews = {one: World.make_reviews(one, 60, START) for one in world.reviews}

    def block_one() -> None:
        world.reviews[BAR] = []

    places = second_refresh(world, block_one)
    assert "1 failed: no reviews came back:\n  Bar" in capsys.readouterr().out
    assert places[BAR]["reviews_plus"]["updated"] == START.isoformat()
    world.started.clear()
    world.refresh(date(2027, 3, 1))
    assert ([BAR], 100, "2027-01-03") in world.started


def test_carrying_on_needs_no_budget_if_every_review_is_fetched(world: World) -> None:
    world.calls_left = 10
    with pytest.raises(AIError):
        world.refresh()
    world.calls_left, world.spent = 10_000, 5.01
    assert len(world.refresh()) == 3


def test_a_place_with_a_new_google_id_does_not_block_the_run(world: World) -> None:
    world.refresh()
    new = f"ChIJ{'moved':_<23}"
    world.reviews[new] = [replace(review, place_id=new) for review in world.reviews.pop(CAFE)]
    world.rows[1] = listing(new)
    assert world.refresh(LATER)[new]["reviews_plus"]["counted"] == 25


def test_the_summary_says_what_changed(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    new = f"ChIJ{'new':_<23}"

    def change() -> None:
        capsys.readouterr()
        world.rows = [listing(STALL), listing(CAFE), listing(BAR, status="CLOSED"), listing(new)]

    places = second_refresh(world, change)
    printed = capsys.readouterr().out
    assert places.keys() == {STALL, CAFE, new}
    assert "1 added:\n  New" in printed
    assert "2 changed:" in printed
    assert "1 closed:\n  Bar" in printed
    assert "1 failed: no reviews came back:\n  New" in printed


def test_a_place_far_from_its_postal_code_is_hidden(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.rows[1] = {**world.rows[1], "latitude": HERE[0] + 0.002}  # about 220 m
    assert world.refresh().keys() == {STALL, BAR}
    assert "1 hidden until fixed:\n  Cafe: it is 222 m from its postal code" in (
        capsys.readouterr().out
    )
    # `make places` must leave it out too.
    places, hidden = ListingStore(world.settings.database).published()
    assert places.keys() - hidden.keys() == {STALL, BAR}


def test_corrections_survive_a_refresh_that_finds_new_reviews(world: World) -> None:
    world.settings.overrides.write_text(
        f"- place_id: {CAFE}\n  date: 2027-01-05\n  change:\n"
        "    name: Better Cafe\n    menu.charges: Nett on menu\n"
        "    menu.dishes: {Satay: {nett_price: 7.5}}\n"
    )
    for places in (world.refresh(), second_refresh(world)):
        cafe = places[CAFE]
        prices = [dish["nett_price"] for dish in cafe["menu"]["dishes"]]
        assert (cafe["name"], cafe["menu"]["charges"], prices) == (
            "Better Cafe", "Nett on menu", [5.0, 7.5, 5.0],
        )  # fmt: skip


def test_date_night_is_decided_by_the_corrected_place_type(world: World) -> None:
    for one in (STALL, CAFE, BAR):
        first, second, *others = world.reviews[one]
        romantic = [replace(review, text=f"{review.text}. Romantic") for review in (first, second)]
        world.reviews[one] = [*romantic, *others]
    world.settings.overrides.write_text(
        f"- {{place_id: {STALL}, date: 2027-01-03, change: {{place_type: Restaurant}}}}\n"
        f"- {{place_id: {CAFE}, date: 2027-01-03, change: {{place_type: Hawker}}}}\n"
    )
    places = world.refresh()
    assert {one: places[one]["date_night"] for one in places} == {STALL: True, CAFE: None, BAR: True}


def test_a_place_the_owner_hides_stays_hidden(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.settings.overrides.write_text(f"- {{place_id: {CAFE}, date: 2027-01-05, hide: true}}")
    assert world.refresh().keys() == {STALL, BAR}
    assert "Cafe: hidden in overrides.yaml" in capsys.readouterr().out
    assert second_refresh(world).keys() == {STALL, BAR}


def test_the_owner_can_show_a_place_that_fails_the_postal_code_check(world: World) -> None:
    world.rows[1] = {**world.rows[1], "latitude": HERE[0] + 0.002}
    world.settings.overrides.write_text(f"- {{place_id: {CAFE}, date: 2027-01-05, hide: false}}")
    assert world.refresh().keys() == {STALL, CAFE, BAR}
    # If the owner takes that back, `make places` must know that the check hid it.
    assert ListingStore(world.settings.database).published()[1].keys() == {CAFE}


@pytest.mark.parametrize(
    ("place_id", "change"), [(CAFE, "adress: 1 Test Rd"), ("ChIJunknown", "name: New")]
)
def test_a_mistake_in_the_corrections_stops_the_run_before_it_spends(
    world: World, place_id: str, change: str
) -> None:
    world.settings.overrides.write_text(
        f"- {{place_id: {place_id}, date: 2027-01-05, change: {{{change}}}}}"
    )
    with pytest.raises(SystemExit, match="overrides.yaml"):
        world.refresh()
    assert (world.started, world.asked, world.published()) == ([], [], {})


def kept_photos(world: World) -> set[str]:
    return {file.stem for file in world.settings.kept.rglob("*") if file.is_file()}


def test_only_the_photos_that_waiting_items_need_are_kept(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    """The cafe's and bar's menus do not mention charges, and nothing says if they have aircon. The
    stall's menu is assumed nett, and it has what is usual for its centre."""
    world.refresh()
    assert kept_photos(world) == {f"r-{one}-menu" for one in (CAFE, BAR)}
    assert raw_files(world) == []
    assert "4 items wait for your answer. Run `make review`." in capsys.readouterr().out

    world.settings.overrides.write_text(
        f"- {{place_id: {CAFE}, date: 2027-01-05, change: {{menu.charges: GST added}}}}"
    )
    second_refresh(world)
    assert not any(CAFE in photo for photo in kept_photos(world))
    assert any(BAR in photo for photo in kept_photos(world))


def test_answers_given_while_a_refresh_runs_are_used_when_it_ends(world: World) -> None:
    world.rows[1] = {**world.rows[1], "latitude": HERE[0] + 0.002}  # far from its postal code
    start = world.start

    def answer_then_start(*asked: Any, **more: Any) -> str:
        world.settings.overrides.write_text(f"- {{place_id: {CAFE}, date: 2027-01-05, hide: false}}")
        return start(*asked, **more)

    world.start = answer_then_start  # type: ignore[method-assign]
    assert world.refresh().keys() == {STALL, CAFE, BAR}


def test_photos_for_review_outlast_a_refresh_that_never_finishes(world: World) -> None:
    world.refresh()
    all_calls = len(world.asked)
    stopped = World(world.folder / "stopped")
    stopped.folder.mkdir()
    stopped.calls_left = all_calls - 1  # after the menus are read, but before the end
    with pytest.raises(AIError):
        stopped.refresh()
    delete_if_old(stopped.settings.raw, LATER)
    assert kept_photos(stopped) == {f"r-{one}-menu" for one in (CAFE, BAR)}


def test_kept_photos_are_never_committed() -> None:
    photo = photo_file(KEPT, "photo")
    done = subprocess.run(["git", "check-ignore", "-q", str(photo)], cwd=module.ROOT)
    assert done.returncode == 0


def test_no_review_text_is_kept_outside_the_raw_folder(world: World) -> None:
    world.refresh()
    for file in (world.settings.database, world.settings.log, world.settings.output):
        assert b"Great laksa" not in file.read_bytes()
    assert len(ReviewStore(world.settings.database).reviews(CAFE)) == 25


def test_a_model_version_that_was_not_tested_stops_the_run(tmp_path: Path) -> None:
    report = tmp_path / "report.md"
    report.write_text("Model: small-5-5 for reviews, large-5-6 for menus.")
    check_tested(["small-5-5", "large-5-6"], report)
    with pytest.raises(RefreshError, match="large-6 has not been tested. Run `make eval` first"):
        check_tested(["small-5-5", "large-6"], report)
