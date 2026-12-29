"""Seam: a whole `make places` run, with corrections the owner typed in `overrides.yaml`."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nettworth.aircon import Aircon
from nettworth.cdc_vouchers import Merchant
from nettworth.date_night import DateNight
from nettworth.menus import Charges, Dish, DishType, Menu, Promotion
from nettworth.overrides import CORRECTABLE
from nettworth.public_fields import FIELDS, Visibility, problems
from nettworth.review_topics import Queue, Topics, Vouchers
from nettworth.reviews import ReviewStore
from nettworth.reviews_plus import Label
from nettworth.spend import Source, Spend
from tests.test_publish import Data
from tests.test_store import row

WEEK = {
    day: ["9 am–5 pm"]
    for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
}


@pytest.fixture
def data(tmp_path: Path) -> Data:
    return Data(tmp_path)


def correct(data: Data, changes: str, place_id: str = "id-1") -> None:
    """Write one entry. `changes` is what the owner types under "change:"."""
    lines = "".join(f"    {line}\n" for line in changes.strip().splitlines())
    data.overrides.write_text(
        f"- place_id: {place_id}\n  date: 2026-12-24\n  change:\n{lines}", encoding="utf-8"
    )


def dish(name: str, printed: str, nett: str, estimated: bool = False) -> Dish:
    without = Decimal(printed) if estimated else None
    return Dish(name, DishType.MAIN, (), Decimal(printed), Decimal(nett), without)


def three_mains(*promotions: Promotion) -> Menu:
    """A menu that does not mention charges, so its nett prices are estimates."""
    prices = {"Laksa": ("10", "11.99"), "Satay": ("20", "23.98"), "Rojak": ("30", "35.97")}
    dishes = tuple(dish(name, *price, estimated=True) for name, price in prices.items())
    return Menu(dishes, Charges.ESTIMATED, "2026-12-01", None, promotions)


ESTIMATE = Spend("$20–30", Decimal("23.98"), Source.MENU, estimated=True, may_have_changed=False)


def nett(place: dict[str, Any]) -> dict[str, float]:
    return {one["name"]: one["nett_price"] for one in place["menu"]["dishes"]}


def test_no_file_means_no_corrections(data: Data) -> None:
    data.listings(row())
    assert data.publish()[0]["name"] == "Test Noodles"


@pytest.mark.parametrize(
    ("typed", "field", "expected"),
    [
        ("name: Better Noodles", "name", "Better Noodles"),
        ("place_type: Cafe", "place_type", "Cafe"),
        ("categories: Coffee, Desserts", "categories", ["Coffee", "Desserts"]),
        ("categories: none", "categories", []),
        ("unit_number: none", "unit_number", None),
        ("lat: 1.3", "lat", 1.3),
        ("google_maps: https://maps.example/1", "google_maps", "https://maps.example/1"),
        ("basics_updated: 2026-12-25", "basics_updated", "2026-12-25"),
        ("cuisines: teochew", "cuisines", ["Teochew", "Chinese"]),
        ("cuisines: none", "cuisines", None),
        ("cuisines: None", "cuisines", None),
        ("cuisines: [none]", "cuisines", None),
        ("unit_number: None", "unit_number", None),
    ],
)
def test_changes_a_basic_field(data: Data, typed: str, field: str, expected: Any) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    correct(data, typed)
    assert data.publish()[0][field] == expected
    assert problems(data.output.parent) == []


def test_a_corrected_address_gives_the_unit_number(data: Data) -> None:
    data.listings(row())
    correct(data, 'address: "8 Test Rd, #02-02, Singapore 069112"')
    [place] = data.publish()
    assert (place["address"][:9], place["unit_number"]) == ("8 Test Rd", "#02-02")


def test_changes_the_hours_of_one_day(data: Data) -> None:
    data.listings(row(open_hours=WEEK))
    correct(data, "hours.monday: closed\nhours.friday: 11:00-14:30, 18:00-02:00")
    hours = data.publish()[0]["hours"]
    assert hours["monday"] == []
    assert hours["friday"] == [["11:00", "14:30"], ["18:00", "02:00"]]
    assert hours["sunday"] == [["09:00", "17:00"]]


def test_unknown_hours_need_all_seven_days(data: Data, capsys: pytest.CaptureFixture[str]) -> None:
    data.listings(row(open_hours=None))
    correct(data, "hours.monday: closed")
    assert data.publish()[0]["hours"] is None
    assert "Test Noodles: hours.monday" in capsys.readouterr().out

    correct(data, "\n".join(f"hours.{day.lower()}: 09:00-17:00" for day in WEEK))
    assert data.publish()[0]["hours"]["sunday"] == [["09:00", "17:00"]]


def test_changes_reviews_plus_and_spend(data: Data) -> None:
    data.listings(row())
    data.reviews(*[Label.COUNTED] * 20)
    data.menu(three_mains(), ESTIMATE)
    correct(data, 'reviews_plus.order_this: Laksa, Satay\nspend.band: "$40-50"')
    [place] = data.publish()
    assert place["reviews_plus"]["order_this"] == ["Laksa", "Satay"]
    assert place["reviews_plus"]["rating"] == 5.0
    assert place["spend"]["band"] == "$40–50"


def test_a_corrected_aircon_answer_drops_the_evidence_for_the_old_one(data: Data) -> None:
    data.listings(row())
    data.aircon(Aircon.YES, (Aircon.YES, Aircon.YES))
    correct(data, "aircon.answer: no\naircon.updated: 2026-12-28")
    assert data.publish()[0]["aircon"] == {
        "answer": "No",
        "review_count": 0,
        "photo_count": 0,
        "source": None,
        "updated": "2026-12-28",
    }
    assert problems(data.output.parent) == []

    correct(data, "aircon.answer: Yes")  # the same answer, so its evidence still holds
    assert data.publish()[0]["aircon"]["photo_count"] == 2

    correct(data, "aircon.answer: Partial\naircon.review_count: 3")
    aircon = data.publish()[0]["aircon"]
    assert (aircon["answer"], aircon["review_count"], aircon["photo_count"]) == ("Partial", 3, 0)


@pytest.mark.parametrize("typed", ["answer: Maybe", "review_count: -1", "photo_count: two", "source: a mall"])
def test_aircon_corrections_must_be_ones_the_app_can_show(data: Data, typed: str) -> None:
    data.listings(row())
    correct(data, f"aircon.{typed}")
    with pytest.raises(SystemExit, match="aircon.* must be"):
        data.publish()


def test_the_date_night_tag_can_be_added_or_taken_away(data: Data) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    correct(data, "date_night: true")
    assert data.publish({"id-1": None})[0]["date_night"] is True
    data.date_night(DateNight.YES, reviews=2)
    correct(data, "date_night: false")
    assert data.publish({"id-1": None})[0]["date_night"] is None  # never false: that says unsuitable
    assert problems(data.output.parent) == []


def test_no_correction_gives_a_hawker_place_the_date_night_tag(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    data.date_night(DateNight.YES, reviews=2)
    correct(data, "place_type: Hawker")
    assert data.publish({"id-1": None})[0]["date_night"] is None
    assert "no effect" not in capsys.readouterr().out

    correct(data, "place_type: Hawker\ndate_night: true")
    assert data.publish({"id-1": None})[0]["date_night"] is None
    assert "Test Noodles: date_night" in capsys.readouterr().out

    correct(data, "place_type: Cafe\ndate_night: true")
    assert data.publish()[0]["date_night"] is True


def test_a_corrected_voucher_answer_drops_the_reviews_behind_the_old_one(data: Data) -> None:
    data.listings(row())
    data.official_list(Merchant("OTHER", "069111", None))
    data.review(1, Label.COUNTED, Topics(vouchers=Vouchers.ACCEPTED))
    correct(data, "cdc_vouchers.answer: On official list")
    assert data.publish()[0]["cdc_vouchers"] == {
        "answer": "On official list",
        "review_count": 0,
        "date": "2026-12-24",  # the day the list was fetched, not the day of the review
    }
    assert problems(data.output.parent) == []

    correct(data, "cdc_vouchers.answer: Reviews say no\ncdc_vouchers.review_count: 3")
    vouchers = data.publish()[0]["cdc_vouchers"]
    # Nobody knows when those reviews were written, so it does not give the list's date.
    assert vouchers == {"answer": "Reviews say no", "review_count": 3, "date": None}


def test_a_voucher_answer_must_be_one_the_app_can_show(data: Data) -> None:
    data.listings(row())
    correct(data, "cdc_vouchers.answer: Not accepted")
    with pytest.raises(SystemExit, match="cdc_vouchers.answer must be"):
        data.publish()


def test_changes_peak_times(data: Data) -> None:
    data.listings(row())  # it has popular times
    correct(data, "peak_times.busiest: Fri, lunch (12-2 pm) and dinner (7-8 pm)")
    assert data.publish()[0]["peak_times"]["busiest"] == ["Fri, lunch (12–2 pm) and dinner (7–8 pm)"]
    correct(data, 'peak_times.busiest: ["Sat, tea (3-4 pm)", "Sun, supper (11 pm-1 am, 2-3 am)"]')
    assert len(data.publish()[0]["peak_times"]["busiest"]) == 2
    correct(data, "peak_times.busiest: none\npeak_times.queue_mealtimes: Dinner, Lunch, Lunch")
    peak_times = data.publish()[0]["peak_times"]
    assert (peak_times["busiest"], peak_times["queue_mealtimes"]) == ([], ["Lunch", "Dinner"])
    assert problems(data.output.parent) == []


@pytest.mark.parametrize(
    "typed",
    [
        "busiest: Friday lunch",
        "busiest: Fri, lunch (12-2 pm), Sat, lunch (12-2 pm)",  # two days need a list
        'busiest: ["Fri, lunch (1-2 pm)", "Sat, lunch (1-2 pm)", "Sun, lunch (1-2 pm)"]',
        'busiest: ["Fri, lunch (1-2 pm)", "Fri, dinner (7-8 pm)"]',
        "busiest: Fri, lunch (12-14 pm)",
        "busiest: []",
        "queue_mealtimes: Brunch",
        "queue_mealtimes: No time given",
    ],
)
def test_peak_times_must_be_written_as_the_app_shows_them(data: Data, typed: str) -> None:
    data.listings(row())
    correct(data, f"peak_times.{typed}")
    with pytest.raises(SystemExit, match="peak_times.* must be"):
        data.publish()


def test_reviews_give_peak_times_only_if_the_corrected_busiest_days_are_none(data: Data) -> None:
    data.listings(row(popular_times=None))
    for number in (1, 2, 3):
        data.review(number, Label.COUNTED, Topics(queues=(Queue.TEA,)))
    ReviewStore(data.database).save_collected("id-1", date(2026, 12, 22))
    correct(data, "peak_times.busiest: Sat, dinner (7-8 pm)")
    peak_times = data.publish()[0]["peak_times"]
    assert (peak_times["busiest"], peak_times["queue_mealtimes"]) == (["Sat, dinner (7–8 pm)"], [])

    data.listings(row())  # now it has popular times, which the owner says are wrong
    correct(data, "peak_times.busiest: none")
    peak_times = data.publish()[0]["peak_times"]
    assert (peak_times["busiest"], peak_times["queue_mealtimes"]) == ([], ["Tea"])


def test_corrected_charges_work_out_nett_prices_and_spend_again(data: Data) -> None:
    data.listings(row(price_range=""))
    data.menu(three_mains(), ESTIMATE)
    correct(data, "menu.charges: Nett on menu\nplace_type: Restaurant")
    [place] = data.publish()
    assert nett(place) == {"Laksa": 10.0, "Satay": 20.0, "Rojak": 30.0}
    assert place["menu"]["charges"] == "Nett on menu"
    assert not any(one["estimated"] for one in place["menu"]["dishes"])
    assert (place["spend"]["band"], place["spend"]["estimated"]) == ("$20–30", False)


@pytest.mark.parametrize(
    ("charges", "laksa"),
    [("Charges added", 11.99), ("Service charge added", 11.0), ("GST added", 10.9)],
)
def test_each_rule_uses_its_own_charges(data: Data, charges: str, laksa: float) -> None:
    data.listings(row())
    data.menu(three_mains(), ESTIMATE)
    correct(data, f"menu.charges: {charges}")
    assert nett(data.publish()[0])["Laksa"] == laksa


def test_only_promotions_priced_by_the_menus_rule_follow_its_new_charges(data: Data) -> None:
    same_rule = Promotion(dish("Lunch Set", "20", "23.98", estimated=True), "2026-12-01")
    own_note = Promotion(dish("Festive Set", "50", "50"), "2026-12-01")
    data.listings(row())
    data.menu(three_mains(same_rule, own_note), ESTIMATE)
    correct(data, "menu.charges: Service charge added")
    found = {one["name"]: one["nett_price"] for one in data.publish()[0]["menu"]["promotions"]}
    assert found == {"Lunch Set": 22.0, "Festive Set": 50.0}


def test_a_new_place_type_changes_what_unstated_charges_mean(data: Data) -> None:
    data.listings(row())
    data.menu(three_mains(), ESTIMATE)  # as a Restaurant
    correct(data, "place_type: Hawker")
    [place] = data.publish()
    assert (place["menu"]["charges"], nett(place)["Laksa"]) == ("Assumed nett", 10.0)


def test_changes_or_hides_one_dish_and_its_effect_on_spend(data: Data) -> None:
    data.listings(row())
    data.menu(three_mains(), ESTIMATE)
    correct(
        data,
        "menu.dishes:\n"
        "  laksa: {nett_price: 60, name: Laksa Special, description: Prawns}\n"
        "  Satay: {type: Side}\n",
    )
    [place] = data.publish()
    assert place["menu"]["dishes"][0] == {
        "name": "Laksa Special", "description": "Prawns", "type": "Main",
        "nett_price": 60.0, "estimated": False,
    }  # fmt: skip
    assert place["menu"]["dishes"][1]["type"] == "Side"
    assert place["spend"]["band"] == "$30–40"  # (60 + 23.98 + 35.97) / 3 = 39.98

    correct(data, "menu.dishes:\n  Rojak: {hide: true}")
    assert nett(data.publish()[0]).keys() == {"Laksa", "Satay"}


def test_dishes_can_be_corrected_in_separate_entries(data: Data) -> None:
    """So that each correction keeps its own date."""
    data.listings(row())
    data.menu(three_mains(), ESTIMATE)
    entry = (
        "- place_id: id-1\n  date: 2026-12-{}\n"
        "  change: {{menu.dishes: {{{}: {{nett_price: 5}}}}}}\n"
    )
    data.overrides.write_text(entry.format(24, "Laksa") + entry.format(25, "Satay"))
    assert nett(data.publish()[0]) == {"Laksa": 5.0, "Satay": 5.0, "Rojak": 35.97}


def test_spend_is_not_an_estimate_once_every_price_is_corrected(data: Data) -> None:
    data.listings(row())
    data.menu(three_mains(), ESTIMATE)
    prices = "\n".join(f"  {name}: {{nett_price: 20}}" for name in ("Laksa", "Satay", "Rojak"))
    correct(data, f"menu.dishes:\n{prices}")
    spend = data.publish()[0]["spend"]
    assert (spend["band"], spend["estimated"]) == ("$20–30", False)


def test_a_corrected_drink_still_counts_by_its_printed_price(data: Data) -> None:
    """A drink printed at $40 or more is for sharing. This one is $35 before charges."""
    menu = three_mains()
    drink = replace(dish("Wine", "35", "41.97"), type=DishType.DRINK)
    data.listings(row(categories=["Restaurant"], address="1 Test Rd"))
    data.menu(replace(menu, dishes=(*menu.dishes, drink)), ESTIMATE)
    correct(data, "menu.dishes: {Wine: {nett_price: 41.5}}")
    [place] = data.publish({"id-1": None})
    assert place["spend"]["band"] == "$60–70"  # 23.98 + 41.50


def test_a_promotion_follows_a_menu_with_its_own_service_charge(data: Data) -> None:
    """15% service and 9% GST make 1.2535."""
    lunch = Promotion(dish("Lunch Set", "20", "25.07"), "2026-12-01")
    menu = Menu((dish("Laksa", "100", "125.35"),), Charges.ADDED, None, "https://a.sg/", (lunch,))
    data.listings(row())
    data.menu(menu)
    correct(data, "menu.charges: Nett on menu")
    assert data.publish()[0]["menu"]["promotions"][0]["nett_price"] == 20.0


def test_changes_a_promotion(data: Data) -> None:
    data.listings(row())
    data.menu(three_mains(Promotion(dish("Lunch Set", "20", "20"), None)), ESTIMATE)
    correct(data, "menu.promotions:\n  Lunch Set: {nett_price: 18.5, month: 2026-11}")
    [found] = data.publish()[0]["menu"]["promotions"]
    assert (found["nett_price"], found["month"]) == (18.5, "2026-11")


def test_says_which_corrections_have_no_effect(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    data.menu(three_mains(), ESTIMATE)
    correct(data, "menu.dishes:\n  Lacksa: {nett_price: 5}\nreviews_plus.rating: 4.5")
    data.publish()
    printed = capsys.readouterr().out
    assert "NEEDS ATTENTION" in printed
    assert "Test Noodles: menu.dishes Lacksa" in printed
    assert "Test Noodles: reviews_plus.rating" in printed


def test_a_hidden_place_is_left_out(data: Data) -> None:
    data.listings(row(), row(place_id="id-2"))
    data.overrides.write_text("- {place_id: id-2, date: 2026-12-24, hide: true}\n")
    places = data.publish({"id-1": None, "id-2": None})
    assert [place["id"] for place in places] == ["id-1"]


def test_an_unknown_place_stops_the_run_and_keeps_the_old_file(data: Data) -> None:
    data.listings(row())
    data.publish()
    before = data.output.read_text()
    correct(data, "name: New", place_id="id-9")
    with pytest.raises(SystemExit, match="overrides.yaml.*\n.*id-9"):
        data.publish()
    assert data.output.read_text() == before


def test_a_place_that_left_the_listings_is_still_known(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED)  # of id-1
    data.listings(row(place_id="id-2"))
    correct(data, "name: New")
    assert ReviewStore(data.database).reviews("id-1")
    data.publish({"id-2": None})
    assert "id-1 is not in the app" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("typed", "problem"),
    [
        ("adress: 1 Test Rd", "there is no field called adress"),
        ("id: id-2", "there is no field called id"),
        ("menu.dishes.printed_price: 5", "there is no field called menu.dishes.printed_price"),
        ("menu.dishes: {Laksa: {price: 5}}", "there is no field called menu.dishes Laksa price"),
        ("date_night: romantic", "date_night must be true"),
        ("place_type: Hawkr", "place_type must be one of Hawker, Bar, Cafe, Restaurant"),
        ("reviews_plus.rating: 11", "reviews_plus.rating must be"),
        ("name:", "name must be"),
        ("hours.monday: 9am to 5pm", "hours.monday must be"),
        ("menu.dishes: {Laksa: {nett_price: cheap}}", "menu.dishes Laksa nett_price must be"),
        ("reviews_plus.freebies_for_reviews: 1", "must be true or false"),
        ("menu.dishes: {Laksa: {hide: 1}}", "menu.dishes Laksa hide must be true or false"),
        ("address: 7 Craig Rd, #01-01, Singapore", 'in quotes if it has a "#"'),  # YAML cuts it
        ("basics_updated: 2026-12-24 10:00:00", "basics_updated must be a date"),
        ("menu.dishes:\n  Laksa: {type: Side}\n  laksa: {hide: true}", "laksa is corrected twice"),
    ],
)
def test_a_mistake_stops_the_run_with_a_clear_message(
    data: Data, typed: str, problem: str
) -> None:
    data.listings(row())
    correct(data, typed)
    with pytest.raises(SystemExit) as stopped:
        data.publish()
    assert problem in str(stopped.value) and "id-1" in str(stopped.value)
    assert not data.output.exists()


@pytest.mark.parametrize(
    "text",
    [
        "- {place_id: id-1, change: {name: New}}",  # no date
        "- {place_id: id-1, date: 2026-12-24}",  # changes nothing
        "- {place_id: id-1, date: 2026-12-24, hide: maybe}",
        "- {place_id: id-1, date: 2026-12-24, hidden: true}",
        "place_id: id-1",
        "- place_id: [",
        "- {place_id: id-1, date: 2026-02-30, hide: true}",
        "- {place_id: id-1, date: 2026-12-24, change: {name: New, name: Newer}}",
    ],
)
def test_an_entry_that_is_not_as_expected_stops_the_run(data: Data, text: str) -> None:
    data.listings(row())
    data.overrides.write_text(text)
    with pytest.raises(SystemExit, match="overrides.yaml"):
        data.publish()


def test_a_place_can_have_several_entries_but_a_field_only_one(data: Data) -> None:
    data.listings(row())
    entry = "- {{place_id: id-1, date: 2026-12-24, change: {{{}}}}}\n"
    data.overrides.write_text(entry.format("name: New") + entry.format("lat: 1.3"))
    [place] = data.publish()
    assert (place["name"], place["lat"]) == ("New", 1.3)
    data.overrides.write_text(entry.format("name: New") + entry.format("name: Newer"))
    with pytest.raises(SystemExit, match="name is corrected twice"):
        data.publish()


def test_a_menu_link_is_not_shown_as_the_source_of_a_menu_from_photos(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    correct(data, "menu.website: https://menu.example/")
    data.menu(None)
    assert data.publish()[0]["menu"]["website"] == "https://menu.example/"
    capsys.readouterr()
    data.menu(three_mains())
    assert data.publish()[0]["menu"]["website"] is None
    assert "Test Noodles: menu.website" in capsys.readouterr().out


def test_the_nearest_stations_are_corrected_together(data: Data) -> None:
    data.listings(row())
    correct(data, "nearest_stations: {Telok Ayer: 6, Maxwell: 4}")
    assert data.publish()[0]["nearest_stations"] == [
        {"name": "Maxwell", "walking_minutes": 4},
        {"name": "Telok Ayer", "walking_minutes": 6},
    ]


@pytest.mark.parametrize(
    "typed", ["{Telok Air: 6}", "{Maxwell: -1}", "{Maxwell: soon}", "Maxwell", "{}",
              "{Maxwell: 1, Telok Ayer: 2, Chinatown: 3}"],
)  # fmt: skip
def test_nearest_stations_must_be_1_or_2_real_ones_with_minutes(data: Data, typed: str) -> None:
    data.listings(row())
    correct(data, f"nearest_stations: {typed}")
    with pytest.raises(SystemExit, match="nearest_stations must be"):
        data.publish()


def test_every_field_the_app_shows_can_be_corrected() -> None:
    """A later ticket that shows a new field must make it correctable too."""
    shown = {
        # Stations are corrected together, because a walk means nothing without its station.
        "nearest_stations" if field.startswith("nearest_stations.") else field
        for field, visibility in FIELDS.items()
        if visibility is Visibility.SHOWN
    }
    assert shown - {"id"} == set(CORRECTABLE)
