"""Seam: what `make review`'s page shows and saves, on an invented database."""

import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import date
from decimal import Decimal
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from nettworth.aircon import Aircon
from nettworth.mrt_by_hand import SetTime, load_set_times, rides_by_hand, save_set_times
from nettworth.mrt_times import Times, save_times
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import Charges, DishType, Menu, PhotoReading, PricedItem, Stated
from nettworth.place_type import PlaceType
from nettworth.raw import photo_file
from nettworth.review_screen import HOST, Refused, Screen, Settings, make_server
from nettworth.review_trains import TrainReview
from nettworth.reviews import ReviewStore
from nettworth.store import ListingStore
from tests.test_overrides import ESTIMATE, dish, three_mains
from tests.test_publish import RATES, RULES, Data
from tests.test_store import row

HAND_RIDE = SetTime(("R1", "R2"), 133, 133, "OneMap finds no route.", "2026-12-20")
WALK = SetTime(("R2", "B1"), 60, 90, "Someone timed it, but OneMap says 400.", "2026-12-20")
MRT = """
wait_minutes: 3
wait_minutes_on: {}
longest_walk_minutes: 12
stop_seconds: 30
lines:
  Red Line: [R1 Joo Koon, R2 Gul Circle]
  Blue Line: [B1 Gul Circle, B2 Tuas Link]
"""


def trains_in(folder: Path) -> TrainReview:
    """Two lines of two stations, with one ride and the walk between the lines to check."""
    trains = TrainReview(
        by_hand=folder / "by_hand.yaml", transfers=folder / "transfers.yaml",
        network=folder / "mrt.yaml", times=folder / "times.json", output=folder / "stations.json",
    )  # fmt: skip
    trains.network.write_text(MRT)
    save_set_times(trains.by_hand, [HAND_RIDE])
    save_set_times(trains.transfers, [WALK])
    where = dict.fromkeys(["R1", "R2", "B1", "B2"], (1.33, 103.68))
    save_times(Times(where, {"B1-B2": 120, "B2-B1": 120}, {}), trains.times)
    return trains


THAI = ["Thai restaurant"]  # a cuisine, so that the place is not asked about it
JANUARY = "2027-01-05"


class Review(Data):
    """An invented database with the page open on it."""

    def __init__(self, folder: Path) -> None:
        super().__init__(folder)
        self.today = date(2026, 12, 24)
        self.kept, self.raw, self.run = folder / "kept", folder / "raw", folder / "run"
        settings = Settings(
            database=self.database, trial={"id-1": None},
            centres={"Test Centre": "069184"}, rules=RULES, rates=RATES,
            overrides=self.overrides, output=self.output, kept=self.kept, photos=(self.raw,),
            run=self.run, trains=trains_in(folder),
        )  # fmt: skip
        self.screen = Screen(settings, lambda: self.today)

    def items(self, *states: str) -> list[dict[str, Any]]:
        """Items about places in these states, or the ones listed for the owner."""
        states = states or ("waiting", "changed")
        found = self.screen.state()["items"]
        return [one for one in found if one["state"] in states and one["place_id"]]

    def train(self, kind: str) -> dict[str, Any]:
        [one] = [one for one in self.screen.state()["items"] if one["kind"] == kind]
        assert isinstance(one, dict)
        return one

    def train_minutes(self, start: str, end: str) -> int:
        """From one station to another in the app's travel time table."""
        data = json.loads(self.screen.trains.output.read_text())
        names = [station["name"] for station in data["stations"]]
        minutes = data["minutes"][names.index(start)][names.index(end)]
        assert isinstance(minutes, int)
        return minutes

    def kinds(self) -> list[str]:
        return [str(one["kind"]) for one in self.items()]

    def answer(self, kind: str, answer: str, typed: str = "") -> None:
        [item] = [one for one in self.items("waiting", "changed", "answered") if one["kind"] == kind]
        self.screen.answer(item["key"], answer, typed)

    def shown(self) -> dict[str, Any]:
        """The place in the app's data file, as the last answer left it."""
        [place] = json.loads(self.output.read_text())["places"]
        assert isinstance(place, dict)
        return place

    def reading(self, photo: str, *prices: tuple[str, str], posted: str = "2026-12-01") -> None:
        items = tuple(PricedItem(name, DishType.MAIN, (), Decimal(cost)) for name, cost in prices)
        MenuStore(self.database).save_reading(
            photo, "id-1", posted, "", PhotoReading(items, Stated.NOTHING, None)
        )
        file = photo_file(self.kept, photo)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(photo.encode())

    def kept_photos(self) -> set[str]:
        return {file.stem for file in (self.kept / "photos").glob("*")}


@pytest.fixture
def review(tmp_path: Path) -> Review:
    return Review(tmp_path)


@pytest.fixture
def unclear(review: Review) -> Review:
    """A restaurant whose menu does not mention charges."""
    review.listings(row(categories=THAI, category=THAI[0], price_range=""))
    review.menu(three_mains(), ESTIMATE)
    return review


MAINS = (("Laksa", "10"), ("Satay", "20"), ("Rojak", "30"))


def pair(review: Review) -> None:
    """A menu with one dish that may be there twice, at two prices."""
    review.listings(row(categories=THAI, category=THAI[0]))
    dishes = (dish("Beer by Tap", "16", "19.18", True), dish("Beer on Tap", "10", "11.99", True))
    review.menu(Menu((*dishes, dish("Laksa", "9", "10.79", True)), Charges.ADDED, "2026-12-01", None))
    MenuStore(review.database).save_names("id-1", "", {"Beer by Tap": "Beer on Tap"})


def hide_one(review: Review) -> None:
    """A stall that the last refresh hid, beside one that it did not."""
    address = "1 Test St, #01-10, Singapore 069148"
    post = {"postal_code": "069148"}
    review.listings(row(address=address, complete_address=post), row(place_id="id-2"))
    ListingStore(review.database).save_published(
        {"id-1": "Test Centre", "id-2": None},
        {"id-1": "OneMap does not know the postal code 069148"},
    )


def places(review: Review) -> dict[str, Any]:
    return {one["id"]: one for one in json.loads(review.output.read_text())["places"]}


# Train times in doubt

RIDE_ENDS = ("Joo Koon", "Gul Circle")
ACROSS = ("Joo Koon", "Tuas Link")  # needs a change at Gul Circle


def test_a_ride_time_set_by_hand_is_listed_with_why_until_the_owner_confirms_it(
    review: Review,
) -> None:
    ride = review.train("ride time")
    assert (ride["place"], ride["state"]) == ("Joo Koon to Gul Circle", "waiting")
    facts = dict(ride["evidence"][0]["facts"])
    assert facts["Line"] == "Red Line"
    assert facts["Our time"] == "133 seconds (2 min 13 s)"
    assert facts["Why"] == "OneMap finds no route."
    review.screen.answer(ride["key"], "right")
    assert review.train("ride time")["state"] == "answered"
    assert review.train_minutes(*RIDE_ENDS) == 5  # a wait of 3 minutes and the ride


def test_the_owners_ride_time_wins_and_goes_into_the_apps_table(review: Review) -> None:
    review.screen.answer(review.train("ride time")["key"], "seconds", " 300 ")
    assert review.train_minutes(*RIDE_ENDS) == 3 + 5
    [entry] = review.screen.state()["entries"]
    assert (entry["place"], entry["says"]) == ("Joo Koon to Gul Circle", ["300 seconds (5 min 0 s)"])
    assert entry["item"] == review.train("ride time")["key"]
    [saved] = load_set_times(review.screen.trains.by_hand)
    assert (saved.used, saved.seconds) == ((300, 300), 133)

    review.screen.undo(entry["id"])
    assert review.train("ride time")["state"] == "waiting"
    assert review.train_minutes(*RIDE_ENDS) == 5
    with pytest.raises(Refused, match="Reload"):
        review.screen.undo(entry["id"])


def test_a_walk_between_trains_is_listed_and_confirming_it_keeps_both_directions(
    review: Review,
) -> None:
    walk = review.train("walk between trains")
    assert (walk["place"], walk["state"]) == ("Gul Circle", "waiting")
    facts = dict(walk["evidence"][0]["facts"])
    assert facts["Lines"] == "Red Line to Blue Line"
    assert facts["Our time"] == "60 seconds (1 min 0 s), and 90 back"
    assert facts["Why"] == "Someone timed it, but OneMap says 400."
    review.screen.answer(walk["key"], "right")
    assert review.train("walk between trains")["state"] == "answered"
    [saved] = load_set_times(review.screen.trains.transfers)
    assert saved.used == (60, 90)


def test_the_owners_walk_is_used_both_ways_and_can_be_undone(review: Review) -> None:
    review.screen.answer(review.train("walk between trains")["key"], "seconds", "600")
    # 3 minutes of waiting and 2:13 on Red, 10 on foot, 3 of waiting and 2 on Blue
    assert review.train_minutes(*ACROSS) == review.train_minutes(*reversed(ACROSS)) == 20
    [entry] = review.screen.state()["entries"]
    review.screen.undo(entry["id"])
    assert review.train_minutes(*ACROSS) == 11
    assert load_set_times(review.screen.trains.transfers) == [WALK]


def test_a_walk_between_lines_that_share_platforms_is_listed_by_their_names(
    review: Review,
) -> None:
    trains = review.screen.trains
    trains.network.write_text(MRT.replace("B1 Gul", "R2 Gul"))
    save_set_times(trains.transfers, [replace(WALK, between=("Red Line", "Blue Line"))])
    assert review.train("walk between trains")["place"] == "Red Line to Blue Line"


def test_only_times_in_doubt_and_on_the_network_are_listed(review: Review) -> None:
    trains = review.screen.trains
    sure, gone = replace(WALK, why="", date=""), replace(WALK, between=("X1", "X2"))
    save_set_times(trains.transfers, [sure, gone])
    save_set_times(trains.by_hand, [replace(HAND_RIDE, between=("X1", "X2"))])
    assert [one for one in review.screen.state()["items"] if not one["place_id"]] == []


@pytest.mark.parametrize("typed", ["", "0", "-5", "2.5", "two", "9999"])
@pytest.mark.parametrize("kind", ["ride time", "walk between trains"])
def test_a_train_time_must_be_whole_seconds(review: Review, kind: str, typed: str) -> None:
    with pytest.raises(Refused, match="seconds"):
        review.screen.answer(review.train(kind)["key"], "seconds", typed)
    assert load_set_times(review.screen.trains.by_hand) == [HAND_RIDE]
    assert load_set_times(review.screen.trains.transfers) == [WALK]


def test_a_ride_time_worked_out_again_is_listed_again_but_the_answer_still_wins(
    review: Review,
) -> None:
    review.screen.answer(review.train("ride time")["key"], "seconds", "300")
    file = review.screen.trains.by_hand
    [saved] = load_set_times(file)
    save_set_times(file, [replace(saved, seconds=150, back=150, date="2027-01-05")])
    assert review.train("ride time")["state"] == "changed"
    assert rides_by_hand(load_set_times(file)) == {"R1-R2": 300, "R2-R1": 300}


@pytest.mark.parametrize("kind", ["ride time", "walk between trains"])
def test_a_train_answer_is_not_half_saved_if_the_table_cannot_be_written(
    review: Review, kind: str
) -> None:
    trains = review.screen.trains
    trains.output.mkdir()  # so it cannot be replaced by a file
    with pytest.raises(OSError):
        review.screen.answer(review.train(kind)["key"], "seconds", "300")
    assert load_set_times(trains.by_hand) == [HAND_RIDE]
    assert load_set_times(trains.transfers) == [WALK]


def test_a_ride_named_the_other_way_round_is_listed(review: Review) -> None:
    save_set_times(review.screen.trains.by_hand, [replace(HAND_RIDE, between=("R2", "R1"))])
    assert review.train("ride time")["place"] == "Gul Circle to Joo Koon"


def test_saving_an_answer_keeps_the_comments_at_the_top_of_the_file(review: Review) -> None:
    file = review.screen.trains.transfers
    file.write_text("# Where these are from\n#\n# Two\n" + file.read_text())
    review.screen.answer(review.train("walk between trains")["key"], "right")
    assert file.read_text().startswith("# Where these are from\n#\n# Two\n- between: [R2, B1]\n")


def test_a_train_answer_is_refused_in_words_if_the_network_has_no_times_yet(
    review: Review,
) -> None:
    review.screen.answer(review.train("ride time")["key"], "right")
    review.screen.trains.network.write_text(MRT.replace("Joo Koon,", "Joo Koon, R3 New,"))
    review.screen.trains.by_hand.write_text(
        review.screen.trains.by_hand.read_text().replace("[R1, R2]", "[R3, R2]")
    )
    key = review.train("ride time")["key"]
    with pytest.raises(Refused, match="make stations"):
        review.screen.answer(key, "seconds", "300")
    [entry] = review.screen.state()["entries"]
    with pytest.raises(Refused, match="make stations"):
        review.screen.undo(entry["id"])
    assert load_set_times(review.screen.trains.by_hand)[0].used == (133, 133)


# Reviewing


def test_lists_every_kind_of_item_in_order(review: Review) -> None:
    hide_one(review)
    names = ("a", "b", "c", "d")
    review.listings(
        *[row(place_id=one, title=one, categories=["Bar"], category="Bar") for one in names],
        row(address="1 Test St, Singapore 069148"),
    )
    store = MenuStore(review.database)
    for one, menu in (("a", None), ("b", three_mains())):
        store.save_menu(one, PlaceMenu(PlaceType.BAR, menu, None, "2026-12-24"))
    twice = Menu((dish("Ale", "9", "9"), dish("Ales", "8", "8")), Charges.NETT, None, None)
    store.save_menu("c", PlaceMenu(PlaceType.BAR, twice, None, "2026-12-24"))
    store.save_names("c", "", {"Ales": "Ale"})
    ListingStore(review.database).save_published(
        dict.fromkeys(("id-1", *names)), {"id-1": "OneMap does not know it"}
    )
    listed = [(str(one["kind"]), one["place"]) for one in review.items()]
    assert listed[:4] == [
        ("charges", "b"), ("hidden", "Test Noodles"), ("two names", "c"), ("no menu", "a"),
    ]  # fmt: skip
    assert {kind for kind, _ in listed[4:]} == {"no cuisine"}


@pytest.mark.parametrize(
    ("answer", "charges", "laksa"),
    [
        ("nett", "Nett on menu", 10.0),
        ("both", "Charges added", 11.99),
        ("service", "Service charge added", 11.0),
        ("gst", "GST added", 10.9),
    ],
)
def test_confirming_charges_works_out_prices_and_spend_again_without_est(
    unclear: Review, answer: str, charges: str, laksa: float
) -> None:
    assert unclear.publish()[0]["spend"]["estimated"]
    unclear.answer("charges", answer)
    menu, spend = unclear.shown()["menu"], unclear.shown()["spend"]
    assert (menu["charges"], menu["dishes"][0]["nett_price"]) == (charges, laksa)
    assert not any(one["estimated"] for one in menu["dishes"])
    assert (spend["band"], spend["estimated"]) == ("$20–30", False)


def test_an_answer_is_saved_at_once_and_survives_closing_the_screen(unclear: Review) -> None:
    assert unclear.kinds() == ["charges"]
    unclear.answer("charges", "nett")
    assert unclear.kinds() == []
    again = Review(unclear.folder)
    assert again.kinds() == []
    assert again.screen.state()["entries"][0]["says"] == ["charges: Nett on menu"]


def test_an_answer_can_be_changed_and_undone(unclear: Review) -> None:
    unclear.answer("charges", "nett")
    unclear.answer("charges", "both")
    [entry] = unclear.screen.state()["entries"]
    assert (entry["says"], entry["place"]) == (["charges: Charges added"], "Test Noodles")
    unclear.screen.undo(entry["id"])
    assert unclear.screen.state()["entries"] == []
    assert unclear.kinds() == ["charges"]
    assert unclear.shown()["menu"]["charges"] == "Charges estimated"
    with pytest.raises(Refused, match="Reload"):
        unclear.screen.undo(entry["id"])


@pytest.mark.parametrize(
    ("answer", "prices"),
    [
        ("first", {"Beer on Tap": 19.18, "Laksa": 10.79}),
        ("second", {"Beer on Tap": 11.99, "Laksa": 10.79}),
        ("two", {"Beer by Tap": 19.18, "Beer on Tap": 11.99, "Laksa": 10.79}),
    ],
)
def test_similar_names_are_one_dish_at_its_right_price_or_two(
    review: Review, answer: str, prices: dict[str, float]
) -> None:
    pair(review)
    [item] = review.items()
    assert [one["title"] for one in item["evidence"]] == ["Beer by Tap", "Beer on Tap"]
    assert item["evidence"][0]["facts"] == (("On the menu", "$16.00"), ("Nett", "$19.18"))
    review.answer("two names", answer)
    assert {one["name"]: one["nett_price"] for one in review.shown()["menu"]["dishes"]} == prices
    assert review.kinds() == []


@pytest.mark.parametrize("answer", ["first", "second"])
@pytest.mark.parametrize("left", [("Beer by Tap",), ("Beer on Tap",)])
def test_one_dish_stays_if_a_later_menu_has_it_once(
    review: Review, answer: str, left: tuple[str]
) -> None:
    """The next menu may have the same price for both, so that they are joined, or drop one."""
    pair(review)
    review.answer("two names", answer)
    review.menu(Menu((dish(left[0], "12", "14.39"),), Charges.ADDED, "2027-01-01", None))
    assert [one["nett_price"] for one in review.publish()[0]["menu"]["dishes"]] == [14.39]


def test_answering_about_a_dish_keeps_what_the_owner_typed_about_it(review: Review) -> None:
    pair(review)
    review.overrides.write_text(
        "- {place_id: id-1, date: 2026-12-21, change: {menu.dishes: "
        "{Beer by Tap: {description: A lager, type: Drink}}}}\n"
    )
    review.answer("two names", "first")
    kept = review.shown()["menu"]["dishes"][0]
    assert (kept["name"], kept["description"], kept["type"]) == ("Beer on Tap", "A lager", "Drink")
    review.screen.correct("id-1", "nett_price", "20", dish="Beer by Tap")
    review.answer("two names", "two")
    assert review.shown()["menu"]["dishes"][0]["nett_price"] == 20.0


def test_a_hidden_place_shows_both_postal_codes_and_can_be_corrected(review: Review) -> None:
    hide_one(review)
    [item] = [one for one in review.items() if one["kind"] == "hidden"]
    facts = dict(item["evidence"][0]["facts"])
    assert facts["Hidden because"] == "OneMap does not know the postal code 069148"
    assert (facts["Postal code on Google"], facts["Postal code of Test Centre"]) == (
        "069148", "069184",
    )  # fmt: skip
    assert item["evidence"][0]["links"][0][0] == "Google Maps"
    with pytest.raises(Refused, match="6 digits"):
        review.answer("hidden", "postal code", "69184")
    review.answer("hidden", "postal code", "069184")
    assert places(review)["id-1"]["address"] == "1 Test St, #01-10, Singapore 069184"


def test_a_postal_code_is_added_if_google_has_none(review: Review) -> None:
    review.listings(row(address="5 Test St, Singapore", complete_address={"postal_code": ""}))
    ListingStore(review.database).save_published({"id-1": None}, {"id-1": "Google gives none"})
    review.answer("hidden", "postal code", "069184")
    assert review.shown()["address"] == "5 Test St, Singapore 069184"


def test_a_hidden_place_can_be_shown_anyway_or_kept_hidden(review: Review) -> None:
    hide_one(review)
    review.answer("hidden", "show")
    assert places(review).keys() == {"id-1", "id-2"}
    review.answer("hidden", "hide")
    assert places(review).keys() == {"id-2"}
    assert not [one for one in review.items() if one["place_id"] == "id-1"]


def test_a_link_to_a_menu_is_shown_in_the_app(review: Review) -> None:
    review.listings(row(categories=THAI))
    review.menu(None)
    with pytest.raises(Refused, match="https://"):
        review.answer("no menu", "link", "menu.example")
    review.answer("no menu", "link", "https://menu.example/a.pdf")
    menu = review.shown()["menu"]
    assert (menu["dishes"], menu["website"]) == ([], "https://menu.example/a.pdf")
    assert review.kinds() == []


def test_a_link_that_was_read_can_be_changed(review: Review) -> None:
    review.listings(row(categories=THAI, category=THAI[0]))
    review.menu(None)
    review.answer("no menu", "link", "https://menu.example/a")
    review.menu(Menu(three_mains().dishes, Charges.NETT, None, "https://menu.example/a"))
    review.answer("no menu", "link", "https://menu.example/b")
    assert review.kinds() == []
    assert review.shown()["menu"]["website"] == "https://menu.example/a"  # where the prices are from
    review.answer("no menu", "none")
    assert review.kinds() == []


def test_a_place_can_have_no_menu_or_no_cuisine(review: Review) -> None:
    review.listings(row())
    review.menu(None)
    assert review.kinds() == ["no menu", "no cuisine"]
    review.answer("no menu", "none")
    review.answer("no cuisine", "none")
    assert review.kinds() == []
    assert (review.shown()["cuisines"], review.shown()["menu"]["website"]) == (None, None)


@pytest.mark.parametrize("answer", ["Yes", "No", "Partial"])
def test_the_owner_can_say_if_a_place_has_aircon(review: Review, answer: str) -> None:
    review.listings(row(categories=THAI))
    review.aircon(Aircon.UNKNOWN)
    review.today = date(2026, 12, 28)
    review.answer("unknown aircon", answer)
    assert review.kinds() == []
    aircon = review.shown()["aircon"]
    assert (aircon["answer"], aircon["updated"]) == (answer, "2026-12-28")
    assert f"aircon: {answer}" in review.screen.state()["entries"][0]["says"]


def test_unknown_aircon_says_why_and_is_asked_again_only_if_an_answer_is_found(review: Review) -> None:
    review.listings(row(categories=THAI))
    review.aircon(Aircon.UNKNOWN)
    [item] = review.items()
    assert item["evidence"][0]["facts"] == (("Reviews and photos", "None of them says"),)
    review.aircon(Aircon.UNKNOWN, (Aircon.YES, Aircon.NO))
    [item] = review.items()
    assert item["evidence"][0]["facts"] == (("Reviews and photos", "2 photos disagree"),)

    review.answer("unknown aircon", "Partial")
    review.aircon(Aircon.UNKNOWN, (Aircon.YES, Aircon.NO, Aircon.NO))
    assert review.kinds() == []  # still Unknown without the owner's answer

    review.aircon(Aircon.YES, (Aircon.YES,) * 4)
    [item] = review.items("changed")
    assert item["evidence"][0]["facts"] == (("Found since", "Yes, from 4 photos"),)
    assert review.publish()[0]["aircon"]["answer"] == "Partial"  # it applies until it is changed


def test_aircon_is_asked_about_only_if_it_was_looked_for_and_not_found(review: Review) -> None:
    review.listings(row(categories=THAI))
    assert review.kinds() == []  # `make places` names the step that was not run
    review.aircon(Aircon.NO)  # usual for its building
    assert review.kinds() == []
    review.aircon(Aircon.UNKNOWN)
    review.overrides.write_text("- {place_id: id-1, date: 2026-12-24, change: {aircon.answer: Yes}}\n")
    assert review.kinds() == []


def test_cuisines_are_saved_as_a_correction(review: Review) -> None:
    review.listings(row())
    for wrong in ("", "Thai, French, Italian, Greek"):
        with pytest.raises(Refused, match="1 to 3"):
            review.answer("no cuisine", "cuisines", wrong)
    review.answer("no cuisine", "cuisines", "teochew")
    assert review.shown()["cuisines"] == ["Teochew", "Chinese"]


def test_what_the_owner_typed_in_the_file_is_kept_and_not_asked_again(unclear: Review) -> None:
    typed = (
        "# My notes\n\n- place_id: id-1   # the noodle shop\n  date: 2026-12-20\n"
        "  change: {address: '9 Test Rd'}\n\n# Seen on the door\n"
        "- {place_id: id-1, date: 2026-12-21, change: {name: Better Noodles}}\n"
    )
    unclear.overrides.write_text(typed)
    unclear.answer("charges", "nett")
    assert unclear.overrides.read_text().startswith(typed)
    unclear.screen.undo(unclear.screen.state()["entries"][-1]["id"])  # the oldest
    left = unclear.overrides.read_text()
    assert left.startswith("# My notes\n") and "9 Test Rd" not in left
    assert "# Seen on the door\n- {place_id: id-1" in left

    indented = "  # Mine\n  - place_id: id-1\n    date: 2026-12-20  # a Sunday\n    change: {name: A}\n"
    unclear.overrides.write_text(indented)
    unclear.answer("charges", "nett")
    assert unclear.overrides.read_text().startswith(indented)

    unclear.overrides.write_text("[{place_id: id-1, date: 2026-12-21, change: {menu.charges: GST added}}]")
    assert unclear.kinds() == []
    unclear.screen.correct("id-1", "name", "New Noodles")  # a layout that cannot be added to
    assert (unclear.shown()["name"], unclear.shown()["menu"]["charges"]) == ("New Noodles", "GST added")


def test_a_mistake_leaves_the_file_and_the_app_as_they_were(unclear: Review) -> None:
    unclear.answer("charges", "nett")
    before = unclear.overrides.read_bytes(), unclear.output.read_bytes()
    with pytest.raises(Refused, match="^Laksa nett_price must be a price"):
        unclear.screen.correct("id-1", "nett_price", "cheap", dish="Laksa")
    assert (unclear.overrides.read_bytes(), unclear.output.read_bytes()) == before


# Dates


def test_shows_when_data_was_collected_and_when_it_was_answered(unclear: Review) -> None:
    ReviewStore(unclear.database).save_collected("id-1", date(2026, 12, 22))
    assert unclear.screen.state()["updated"] == "2026-12-24"
    assert unclear.items()[0]["collected"] == "2026-12-22"
    unclear.today = date(2026, 12, 26)
    unclear.answer("charges", "nett")
    [item] = unclear.items("answered")
    assert (item["answered"]["date"], item["answered"]["data"]) == ("2026-12-26", "2026-12-22")


def test_an_answer_still_applies_to_a_newer_menu_but_is_asked_again(unclear: Review) -> None:
    unclear.answer("charges", "nett")
    newer = Menu((dish("Laksa", "12", "14.39", True),), Charges.ESTIMATED, "2027-01-01", None)
    saved = PlaceMenu(PlaceType.RESTAURANT, newer, None, JANUARY)
    MenuStore(unclear.database).save_menu("id-1", saved)
    [item] = unclear.items()
    assert (item["state"], item["answered"]["data"], item["collected"]) == (
        "changed", "2026-12-24", JANUARY,
    )  # fmt: skip
    [place] = unclear.publish()
    assert place["menu"]["dishes"][0]["nett_price"] == 12.0

    unclear.today = date.fromisoformat(JANUARY)
    unclear.answer("charges", "nett")
    assert unclear.items() == []


def test_a_later_date_alone_is_not_a_change(unclear: Review) -> None:
    unclear.answer("charges", "nett")
    saved = PlaceMenu(PlaceType.RESTAURANT, three_mains(), ESTIMATE, JANUARY)
    MenuStore(unclear.database).save_menu("id-1", saved)
    assert unclear.items() == []


def test_other_answers_are_asked_again_if_something_is_found(review: Review) -> None:
    review.listings(row(web_site=""))
    review.menu(None)
    review.answer("no menu", "link", "https://menu.example/")
    review.answer("no cuisine", "none")
    from_link = Menu(three_mains().dishes, Charges.NETT, None, "https://menu.example/")
    review.menu(from_link)  # the link was read, which is what the owner asked for
    assert [str(one["kind"]) for one in review.items()] == ["no cuisine"]  # there are dishes now
    review.menu(three_mains())
    assert [(str(one["kind"]), str(one["state"])) for one in review.items()] == [
        ("no menu", "changed"), ("no cuisine", "changed"),
    ]  # fmt: skip


# Photos


def test_photos_are_deleted_once_their_item_is_answered(unclear: Review) -> None:
    unclear.reading("menu", *MAINS)
    unclear.reading("old", *MAINS, posted="2026-01-01")  # not used for the menu
    trial = photo_file(unclear.raw, "menu")
    trial.parent.mkdir(parents=True)
    trial.write_bytes(b"the trial's own")
    assert unclear.items()[0]["evidence"][0]["photos"] == ["menu"]
    unclear.answer("charges", "nett")
    assert unclear.kept_photos() == set()
    assert trial.exists()


def test_hiding_a_place_keeps_the_photos_of_what_was_not_answered(unclear: Review) -> None:
    unclear.reading("menu", *MAINS)
    unclear.screen.correct("id-1", "hide", True)
    assert unclear.items() == []
    unclear.screen.correct("id-1", "hide", None)
    assert unclear.items()[0]["evidence"][0]["photos"] == ["menu"]


def test_an_undone_answer_says_that_its_photo_is_gone(unclear: Review) -> None:
    unclear.reading("menu", *MAINS)
    unclear.answer("charges", "nett")
    unclear.screen.undo(unclear.screen.state()["entries"][0]["id"])
    [evidence] = unclear.items()[0]["evidence"]
    assert (evidence["photos"], evidence["deleted"]) == ([], 1)


def test_each_price_has_the_photos_that_show_it(review: Review) -> None:
    pair(review)
    review.reading("one", ("Beer by Tap", "16"), ("Laksa", "9"), ("Soup", "3"))
    review.reading("two", ("on tap BEER", "10"))
    review.reading("three", ("Beer on Tap", "11"))  # outvoted, so its price is not in question
    assert [one["photos"] for one in review.items()[0]["evidence"]] == [["one"], ["two"]]


# While a refresh is unfinished


def test_answers_during_a_refresh_are_saved_but_not_published(unclear: Review) -> None:
    unclear.publish()
    unclear.reading("menu", *MAINS)
    unclear.run.mkdir()
    (unclear.run / "run.json").write_text("{}")
    assert unclear.screen.state()["refreshing"]
    unclear.answer("charges", "nett")
    assert unclear.kinds() == []
    assert unclear.shown()["menu"]["charges"] == "Charges estimated"
    assert unclear.kept_photos() == {"menu"}


# Any place


def test_any_place_can_be_corrected_without_being_asked(unclear: Review) -> None:
    correct = unclear.screen.correct
    correct("id-1", "name", "Better Noodles")
    correct("id-1", "address", "9 Test Rd, #02-02, Singapore 069112")
    correct("id-1", "place_type", "Cafe")
    correct("id-1", "cuisines", "teochew")
    correct("id-1", "nett_price", "12.50", dish="Laksa")
    correct("id-1", "name", "Curry Laksa", dish="Laksa")
    correct("id-1", "hide", True, dish="Satay")
    place = unclear.shown()
    assert (place["name"], place["unit_number"], place["place_type"]) == (
        "Better Noodles", "#02-02", "Cafe",
    )  # fmt: skip
    assert place["cuisines"] == ["Teochew", "Chinese"]
    assert [(one["name"], one["nett_price"]) for one in place["menu"]["dishes"]] == [
        ("Curry Laksa", 12.5), ("Rojak", 35.97),
    ]  # fmt: skip
    form = unclear.screen.place("id-1")
    assert form["fields"]["name"] == "Better Noodles"
    assert form["corrected"] == ["name", "address", "place_type", "cuisines"]
    assert form["dishes"][0] == {
        "dish": "Laksa", "name": "Curry Laksa", "nett_price": "12.50", "hide": False,
        "same_as": None, "corrected": ["name", "nett_price"],
    }  # fmt: skip

    correct("id-1", "nett_price", None, dish="Laksa")
    correct("id-1", "name", None)
    assert unclear.shown()["name"] == "Test Noodles"
    assert unclear.shown()["menu"]["dishes"][0]["nett_price"] == 11.99


def test_a_field_is_only_ever_corrected_in_one_entry(unclear: Review) -> None:
    unclear.answer("charges", "nett")
    unclear.screen.correct("id-1", "menu.charges", "GST added")
    assert unclear.shown()["menu"]["charges"] == "GST added"
    unclear.answer("charges", "both")
    assert unclear.shown()["menu"]["charges"] == "Charges added"
    unclear.screen.correct("id-1", "menu.charges", None)
    assert (unclear.kinds(), unclear.screen.state()["entries"]) == (["charges"], [])


def test_a_place_can_be_hidden_and_shown_again(review: Review) -> None:
    hide_one(review)
    review.screen.correct("id-2", "hide", True)
    review.answer("hidden", "show")
    assert places(review).keys() == {"id-1"}
    review.screen.correct("id-2", "hide", None)
    assert places(review).keys() == {"id-1", "id-2"}


def test_charges_cannot_be_settled_as_an_estimate(unclear: Review) -> None:
    with pytest.raises(Refused, match="what the menu says"):
        unclear.screen.correct("id-1", "menu.charges", "Charges estimated")
    assert unclear.kinds() == ["charges"]


def test_says_if_a_correction_did_not_work_as_typed(review: Review) -> None:
    review.listings(row(categories=THAI))
    review.menu(three_mains())
    review.screen.correct("id-1", "cuisines", "Frnech")
    assert review.screen.notes == ["New cuisine: Frnech. Is it spelled right?"]
    review.screen.correct("id-1", "cuisines", "teochew")
    assert review.screen.notes == []


def test_other_fields_cannot_be_corrected_here(unclear: Review) -> None:
    for place, field in (("id-1", "reviews_plus.rating"), ("id-9", "name")):
        with pytest.raises(Refused, match="no such"):
            unclear.screen.correct(place, field, "5")


# The web server


@pytest.fixture
def port(unclear: Review) -> Iterator[int]:
    unclear.reading("menu", *MAINS)
    server = make_server(unclear.screen, port=0)
    assert server.server_address[0] == HOST == "127.0.0.1"
    Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_port
    server.shutdown()
    server.server_close()


def ask(
    port: int, path: str, body: Any = None, headers: dict[str, str] | None = None
) -> tuple[int, bytes]:
    connection = HTTPConnection(HOST, port, timeout=5)
    connection.request(
        "GET" if body is None else "POST", path, body and json.dumps(body), headers or {}
    )
    answer = connection.getresponse()
    return answer.status, answer.read()


def test_the_page_needs_no_login_and_saves_answers(port: int, unclear: Review) -> None:
    assert ask(port, "/")[0] == 200
    item, *_ = json.loads(ask(port, "/review-api/state")[1])["items"]
    assert ask(port, f"/review-api/photo/{item['evidence'][0]['photos'][0]}") == (200, b"menu")
    status, body = ask(port, "/review-api/answer", {"key": item["key"], "answer": "nett"})
    assert (status, json.loads(body)["items"][0]["state"]) == (200, "answered")
    assert unclear.shown()["menu"]["charges"] == "Nett on menu"
    assert json.loads(ask(port, "/review-api/place?id=id-1")[1])["fields"]["name"] == "Test Noodles"


def test_a_refused_answer_says_why(port: int) -> None:
    status, body = ask(port, "/review-api/answer", {"key": "[]", "answer": "nett"})
    assert status == 400 and "Reload" in json.loads(body)["error"]


@pytest.mark.parametrize(
    "headers", [{"Origin": "https://evil.example"}, {"Host": "evil.example"}, {"Origin": "null"}]
)
def test_other_websites_cannot_use_it(port: int, unclear: Review, headers: dict[str, str]) -> None:
    [item] = unclear.items()
    asked = {"key": item["key"], "answer": "nett"}
    assert ask(port, "/review-api/answer", asked, headers)[0] == 403
    assert ask(port, "/review-api/state", headers=headers)[0] == 403
    assert not unclear.overrides.exists()


def test_only_photos_can_be_opened(port: int, unclear: Review) -> None:
    (unclear.kept / "secret.jpg").write_text("no")
    for path in ("../secret", "%2e%2e%2fsecret", "missing"):
        assert ask(port, f"/review-api/photo/{path}")[0] == 404
