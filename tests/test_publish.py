"""Seam: a whole `make places` run, from an invented database to the file the app reads."""

import json
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nettworth.aircon import Aircon, AirconAnswer
from nettworth.cdc_vouchers import Merchant
from nettworth.cuisines import CuisineRules
from nettworth.date_night import DateNight
from nettworth.date_night_store import DateNightStore
from nettworth.dish_store import DishStore
from nettworth.dishes import Opinion
from nettworth.label_store import LabelStore
from nettworth.menu_store import MenuStore, PlaceMenu
from nettworth.menus import Charges, Dish, DishType, Kind, Menu, Promotion, Rates
from nettworth.merchant_list import MerchantStore
from nettworth.place_type import PlaceType
from nettworth.public_fields import problems
from nettworth.public_schema import mistakes
from nettworth.publish import publish
from nettworth.review_topics import Category, Queue, Topics, Vouchers
from nettworth.reviews import Photo, Review, ReviewStore
from nettworth.reviews_plus import Label
from nettworth.spend import Source, Spend
from nettworth.stall_numbers import StallNumberStore
from nettworth.station_walks import StationWalkStore
from nettworth.store import ListingStore
from tests.test_store import row, write

SCHEMA = Path(__file__).parent.parent / "app" / "public" / "data" / "schema.json"
RULES = CuisineRules({}, {"Teochew": "Chinese"}, frozenset({"Chinese"}), frozenset())
RATES = Rates(Decimal("0.10"), Decimal("0.09"))
TRIAL = {"id-1": "Test Food Centre"}  # place ID to hawker centre


class Data:
    """An invented database and the file made from it."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.database = folder, folder / "test.sqlite"
        self.output = folder / "public" / "places.json"
        self.overrides = folder / "overrides.yaml"

    def listings(self, *rows: dict[str, Any]) -> None:
        file = write(self.folder / "raw.jsonl", *rows)
        ListingStore(self.database).replace_from([file], date(2026, 12, 23))

    def review(self, number: int, label: Label, topics: Topics) -> None:
        review = Review(f"r{number}", "id-1", f"2026-12-{number:02}", 5, "REVIEW", "", "en", ())
        reviews = ReviewStore(self.database)
        reviews.save_reviews([review])
        reviews.save_labels([(review.review_id, label, "")])
        LabelStore(self.database).save_topics([(review.review_id, "id-1", topics, "")])

    def reviews(self, *labels: Label, stars: int = 5, collected: str = "2026-12-23") -> None:
        """Store one review a day, the first on 1 December 2026."""
        reviews = ReviewStore(self.database)
        for number, label in enumerate(labels):
            day = date.fromordinal(date(2026, 12, 1).toordinal() + number).isoformat()
            reviews.save_reviews([Review(f"r{number}", "id-1", day, stars, "TEXT", "", "en", ())])
            reviews.save_labels([(f"r{number}", label, "")])
        reviews.save_collected("id-1", date.fromisoformat(collected))

    def dishes(self, *said: dict[str, Opinion], same: dict[str, str] | None = None) -> None:
        """What the first review, the second and so on say of each dish, and any repeated names."""
        store = DishStore(self.database)
        reviews = {f"r{number}": one for number, one in enumerate(said)}
        store.save("id-1", reviews, dict.fromkeys(reviews, ""))
        store.save_names("id-1", "", same or {})

    def aircon(self, answer: Aircon, photos: tuple[Aircon, ...] = ()) -> None:
        """Store what each photo shows, and the answer worked out on 24 December 2026."""
        reviews, labels = ReviewStore(self.database), LabelStore(self.database)
        reviews.save_photos("id-1", [Photo(f"p{n}", "2026-12-01", "") for n in range(len(photos))])
        for number, shown in enumerate(photos):
            labels.save_photo(f"p{number}", "id-1", shown, "")
        labels.save_answer("id-1", AirconAnswer(answer, 0, len(photos)), "2026-12-24")

    def date_night(self, answer: DateNight, reviews: int = 0) -> None:
        """Store the answer worked out on 24 December 2026, and how many reviews suggested it."""
        DateNightStore(self.database).save_answer("id-1", answer, reviews, "2026-12-24")

    def official_list(self, *merchants: Merchant) -> None:
        """Store the CDC voucher list as it was on 24 December 2026."""
        MerchantStore(self.database).replace(list(merchants), date(2026, 12, 24))

    def menu(self, menu: Menu | None, spend: Spend | None = None) -> None:
        """Store what `make menus` worked out on 24 December 2026."""
        saved = PlaceMenu(PlaceType.RESTAURANT, menu, spend, "2026-12-24")
        MenuStore(self.database).save_menu("id-1", saved)

    def publish(self, places: dict[str, str | None] | None = None) -> list[dict[str, Any]]:
        publish(
            places or dict(TRIAL),
            self.database,
            RULES,
            RATES,
            self.overrides,
            self.output,
            date(2026, 12, 24),
        )
        data = json.loads(self.output.read_text())
        assert list(mistakes(data, json.loads(SCHEMA.read_text()))) == []
        found: list[dict[str, Any]] = data["places"]
        return found


@pytest.fixture
def data(tmp_path: Path) -> Data:
    return Data(tmp_path)


def test_publishes_the_basics_of_a_place(data: Data) -> None:
    week = {day: ["Closed"] for day in ("Tuesday", "Wednesday", "Thursday", "Friday")}
    week |= {"Monday": ["9 am–2:30 pm"], "Saturday": ["6 pm–1 am"], "Sunday": ["Closed"]}
    data.listings(row(open_hours=week, address="7 Test Rd, #01-01 Test Noodles, Singapore 069111"))
    [place] = data.publish()
    assert place == {
        "id": "id-1",
        "name": "Test Noodles",
        "place_type": "Hawker",
        "cuisines": None,
        "categories": [],
        "date_night": None,
        "address": "7 Test Rd, #01-01, Singapore 069111",
        "unit_number": "#01-01",
        "lat": 1.2793,
        "lon": 103.8467,
        "google_maps": "https://www.google.com/maps/search/?api=1&query=Test+Noodles"
        "&query_place_id=id-1",
        "nearest_stations": None,
        "hours": {
            "monday": [["09:00", "14:30"]],
            "tuesday": [],
            "wednesday": [],
            "thursday": [],
            "friday": [],
            "saturday": [["18:00", "01:00"]],
            "sunday": [],
        },
        "basics_updated": "2026-12-23",
        "reviews_plus": None,
        "menu": None,
        "spend": None,
        "aircon": None,
        "cdc_vouchers": None,
        "peak_times": {
            "busiest": ["Mon, lunch (12–1 pm)"],
            "queue_mealtimes": [],
            "updated": "2026-12-23",
        },
    }


def test_publishes_the_nearest_stations_of_where_the_place_is_shown(data: Data) -> None:
    data.listings(row())
    here, there = ([{"name": name, "walking_minutes": 3}] for name in ("Telok Ayer", "Maxwell"))
    store = StationWalkStore(data.database)
    store.save((1.2793, 103.8467), here)
    store.save((1.28, 103.8467), there)
    assert data.publish()[0]["nearest_stations"] == here
    data.overrides.write_text(
        "- {place_id: id-1, date: 2026-12-24, change: {lat: 1.28}}\n", encoding="utf-8"
    )
    assert data.publish()[0]["nearest_stations"] == there


def test_a_stall_number_comes_from_its_sign_only_if_the_address_has_none(data: Data) -> None:
    StallNumberStore(data.database).save("photo", "id-1", "#01-99", "")
    data.listings(row(address="7 Test Rd, Singapore 069111"))
    assert data.publish()[0]["unit_number"] == "#01-99"
    data.listings(row(address="7 Test Rd, #01-01, Singapore 069111"))
    assert data.publish()[0]["unit_number"] == "#01-01"


def test_the_name_and_menu_can_give_a_cuisine(data: Data) -> None:
    menu = Menu((), Charges.ASSUMED_NETT, None, None)
    data.menu(menu)
    MenuStore(data.database).save_cuisines("id-1", "", ["Thai"])
    data.listings(row(title="Teochew Noodles"))
    assert data.publish()[0]["cuisines"] == ["Teochew", "Chinese", "Thai"]


def test_a_place_with_no_cuisine_is_named(data: Data, capsys: pytest.CaptureFixture[str]) -> None:
    data.listings(row())
    assert data.publish()[0]["cuisines"] is None
    said = "1 place has no cuisine: Test Noodles. Add it with `make review`."
    assert said in capsys.readouterr().out
    data.overrides.write_text("- {place_id: id-1, date: 2026-12-24, change: {cuisines: none}}")
    data.publish()
    assert "no cuisine" not in capsys.readouterr().out


def test_missing_hours_are_unknown(data: Data) -> None:
    data.listings(row(open_hours=None))
    assert data.publish()[0]["hours"] is None


def test_only_counted_reviews_decide_cuisines_and_categories(data: Data) -> None:
    data.listings(row())
    says = Topics(cuisines=("Teochew",), categories=(Category.DESSERTS,))
    for number in (1, 2):
        data.review(number, Label.COUNTED, says)
    data.review(3, Label.FREEBIE, says)
    assert (data.publish()[0]["cuisines"], data.publish()[0]["categories"]) == (None, [])

    data.review(4, Label.COUNTED, says)
    [place] = data.publish()
    assert place["cuisines"] == ["Chinese", "Teochew"]
    assert place["categories"] == ["Desserts"]


def test_the_menu_can_give_a_category(data: Data) -> None:
    data.listings(row())
    beers = tuple(
        Dish(name, DishType.DRINK, (Kind.ALCOHOL,), Decimal(9), Decimal(9), None)
        for name in ("Ale", "Lager", "Stout", "Porter", "Pilsner")
    )
    menu = Menu(beers, Charges.ASSUMED_NETT, None, None)
    MenuStore(data.database).save_menu("id-1", PlaceMenu(PlaceType.HAWKER, menu, None, "2026-12-24"))
    assert data.publish()[0]["categories"] == ["Drinks"]


def test_nothing_internal_is_published(data: Data) -> None:
    data.listings(row())
    data.review(1, Label.COUNTED, Topics())
    data.publish()
    assert problems(data.output.parent) == []
    assert "REVIEW" not in data.output.read_text()


def queues_at(data: Data, *mealtimes: Queue, label: Label = Label.COUNTED) -> None:
    """Store one review for each of these, collected on 22 December 2026."""
    for number, queue in enumerate(mealtimes, start=1):
        data.review(number, label, Topics(queues=(queue,)))
    ReviewStore(data.database).save_collected("id-1", date(2026, 12, 22))


def test_popular_times_come_before_what_reviews_say(data: Data) -> None:
    data.listings(row(popular_times={"Friday": {"12": 100, "13": 85}, "Saturday": {"19": 90}}))
    queues_at(data, *[Queue.TEA] * 3)
    assert data.publish()[0]["peak_times"] == {
        "busiest": ["Fri, lunch (12–2 pm)", "Sat, dinner (7–8 pm)"],
        "queue_mealtimes": [],
        "updated": "2026-12-23",  # when the listing was collected
    }
    assert problems(data.output.parent) == []


# A review left out of the rating can still say truly that there was a queue.
@pytest.mark.parametrize("label", [Label.COUNTED, Label.FREEBIE])
def test_without_popular_times_3_reviews_can_give_a_mealtime(data: Data, label: Label) -> None:
    data.listings(row(popular_times=None))
    queues_at(data, *[Queue.LUNCH] * 3, Queue.DINNER, label=label)
    assert data.publish()[0]["peak_times"] == {
        "busiest": [],
        "queue_mealtimes": ["Lunch"],
        "updated": "2026-12-22",  # when the reviews were collected
    }
    assert problems(data.output.parent) == []


def test_peak_times_nobody_mentions_are_not_the_same_as_never_looking(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row(popular_times=None))
    assert data.publish()[0]["peak_times"] is None
    assert "Peak times at 1 place: Test Noodles" in capsys.readouterr().out

    queues_at(data, Queue.LUNCH, Queue.LUNCH, Queue.NO_TIME)
    unknown = {"busiest": [], "queue_mealtimes": [], "updated": "2026-12-22"}
    assert data.publish()[0]["peak_times"] == unknown
    assert "Peak times at" not in capsys.readouterr().out

    unread = Review("new", "id-1", "2026-12-21", 5, "TEXT", "", "en", ())
    ReviewStore(data.database).save_reviews([unread])
    assert data.publish()[0]["peak_times"] is None


LIKED, NEUTRAL, DISLIKED = Opinion.POSITIVE, Opinion.NEUTRAL, Opinion.NEGATIVE


def test_publishes_reviews_plus_and_dishes_without_any_internal_count(data: Data) -> None:
    data.listings(row())
    data.reviews(*[Label.COUNTED] * 20, Label.BLANK, Label.LOW_DETAIL, stars=4)
    data.dishes(
        {"Thunder Tea Rice": LIKED, "Laksa": LIKED, "Satay": DISLIKED, "Rojak": LIKED},
        {"Thunder Tea Rice": LIKED, "Laksa": LIKED, "Satay": DISLIKED, "Rojak": LIKED},
        {"Lei Cha": LIKED, "Laksa": LIKED, "Satay": DISLIKED},
        {"Lei Cha": NEUTRAL},
        same={"Lei Cha": "Thunder Tea Rice"},
    )
    assert data.publish()[0]["reviews_plus"] == {
        "rating": 4.0,
        "counted": 20,
        "oldest": "2026-12-01",
        "newest": "2026-12-20",
        "freebies_for_reviews": False,
        "order_this": ["Thunder Tea Rice", "Laksa"],
        "maybe_skip": ["Satay"],
        "updated": "2026-12-23",
    }
    assert problems(data.output.parent) == []


def test_too_few_counted_reviews_give_no_rating(data: Data) -> None:
    data.listings(row())
    data.reviews(*[Label.COUNTED] * 19)
    found = data.publish()[0]["reviews_plus"]
    assert (found["rating"], found["counted"]) == (None, 19)


def test_a_freebie_review_in_the_last_12_months_sets_the_label(data: Data) -> None:
    data.listings(row())
    data.reviews(Label.FREEBIE)
    assert data.publish()[0]["reviews_plus"]["freebies_for_reviews"] is True


def test_a_place_whose_reviews_were_never_labelled_is_unknown(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    ReviewStore(data.database).save_collected("id-1", date(2026, 12, 23))
    assert data.publish()[0]["reviews_plus"] is None
    assert "Reviews+ at 1 place: Test Noodles" in capsys.readouterr().out


def test_dishes_are_unknown_if_counted_reviews_were_never_read_for_them(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED)
    found = data.publish()[0]["reviews_plus"]
    assert (found["order_this"], found["maybe_skip"]) == (None, None)
    assert "Dishes at 1 place: Test Noodles" in capsys.readouterr().out

    data.dishes({})  # read, and nothing found
    found = data.publish()[0]["reviews_plus"]
    assert (found["order_this"], found["maybe_skip"]) == ([], [])


def test_not_enough_dish_mentions_needs_every_counted_review_to_be_read(data: Data) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED)
    data.dishes({})  # the first review names no dish
    assert data.publish()[0]["reviews_plus"]["order_this"] == []

    data.reviews(*[Label.COUNTED] * 4)  # three new ones, which nobody has read for dishes
    assert data.publish()[0]["reviews_plus"]["order_this"] is None


def test_publishes_the_aircon_answer_with_its_evidence_count_and_date(data: Data) -> None:
    data.listings(row())
    data.aircon(Aircon.PARTIAL, (Aircon.PARTIAL, Aircon.PARTIAL))
    assert data.publish()[0]["aircon"] == {
        "answer": "Partial",
        "review_count": 0,
        "photo_count": 2,
        "source": None,
        "updated": "2026-12-24",
    }
    assert problems(data.output.parent) == []


ELSEWHERE = Merchant("TEST NOODLES", "069184", None)


def test_a_place_on_the_official_voucher_list_says_when_it_was_checked(data: Data) -> None:
    data.listings(row())
    data.official_list(ELSEWHERE, Merchant("TEST NOODLES PTE LTD", "069111", "#01-01"))
    assert data.publish()[0]["cdc_vouchers"] == {
        "answer": "On official list",
        "review_count": 0,
        "date": "2026-12-24",
    }
    assert problems(data.output.parent) == []


@pytest.mark.parametrize(
    ("centre", "answer", "photos", "source"),
    [
        ("Test Food Centre", Aircon.NO, (), "Usual for its hawker centre"),
        (None, Aircon.YES, (), "Usual for its mall"),
        # One photo cannot contradict what is usual, so the answer did not come from it.
        ("Test Food Centre", Aircon.NO, (Aircon.YES,), "Usual for its hawker centre"),
        ("Test Food Centre", Aircon.NO, (Aircon.NO,), None),
        (None, Aircon.UNKNOWN, (), None),
        (None, Aircon.UNKNOWN, (Aircon.YES, Aircon.NO), None),
    ],
)
def test_aircon_says_if_it_is_only_what_is_usual_for_the_building(
    data: Data, centre: str | None, answer: Aircon, photos: tuple[Aircon, ...], source: str | None
) -> None:
    data.listings(row())
    data.aircon(answer, photos)
    aircon = data.publish({"id-1": centre})[0]["aircon"]
    assert (aircon["answer"], aircon["photo_count"], aircon["source"]) == (answer, len(photos), source)
    assert problems(data.output.parent) == []


def test_aircon_is_not_put_down_to_a_building_if_labels_are_newer_than_the_answer(data: Data) -> None:
    """`make labels` can stop after reading a photo, before it decides again."""
    data.listings(row())
    data.aircon(Aircon.YES, (Aircon.YES,))
    ReviewStore(data.database).save_photos("id-1", [Photo("new", "2026-12-02", "")])
    LabelStore(data.database).save_photo("new", "id-1", Aircon.NO, "")
    aircon = data.publish({"id-1": None})[0]["aircon"]
    assert (aircon["answer"], aircon["photo_count"], aircon["source"]) == ("Yes", 1, None)


def test_a_place_whose_aircon_was_never_decided_is_named(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    assert data.publish()[0]["aircon"] is None
    assert "Aircon at 1 place: Test Noodles" in capsys.readouterr().out
    data.aircon(Aircon.UNKNOWN)
    data.publish()
    assert "Aircon at" not in capsys.readouterr().out


def test_reviews_say_if_a_place_not_on_the_list_takes_vouchers(data: Data) -> None:
    """Even a review that Reviews+ leaves out, because it can still know this."""
    data.listings(row())
    data.official_list(ELSEWHERE)
    data.review(1, Label.COUNTED, Topics(vouchers=Vouchers.ACCEPTED))
    data.review(2, Label.LOW_DETAIL, Topics(vouchers=Vouchers.ACCEPTED))
    data.review(3, Label.COUNTED, Topics())
    assert data.publish()[0]["cdc_vouchers"] == {
        "answer": "Reviews say yes",
        "review_count": 2,
        "date": "2026-12-02",
    }


def test_a_place_that_nothing_mentions_is_only_not_found_on_the_list(data: Data) -> None:
    data.listings(row())
    data.official_list(ELSEWHERE)
    assert data.publish()[0]["cdc_vouchers"] == {
        "answer": "Not found on official list",
        "review_count": 0,
        "date": "2026-12-24",
    }


def test_the_official_list_is_searched_for_the_corrected_place(data: Data) -> None:
    data.listings(row())
    data.official_list(Merchant("BETTER NOODLES", "069184", "#01-09"))
    data.overrides.write_text(
        "- place_id: id-1\n  date: 2026-12-24\n  change:\n    name: Better Noodles\n"
        '    address: "1 Kadayanallur St, Singapore 069184"\n    unit_number: "#01-09"\n',
        encoding="utf-8",
    )
    assert data.publish()[0]["cdc_vouchers"]["answer"] == "On official list"


def test_vouchers_are_unknown_until_the_list_is_fetched(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    assert data.publish()[0]["cdc_vouchers"] is None
    assert "CDC vouchers at 1 place: Test Noodles" in capsys.readouterr().out


def test_a_place_that_reviews_call_a_date_night_has_only_the_tag(data: Data) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    data.date_night(DateNight.YES, reviews=7)
    [place] = data.publish({"id-1": None})
    assert place["date_night"] is True
    assert "date_night_reviews" not in place
    assert problems(data.output.parent) == []


def test_no_tag_reads_the_same_whether_or_not_the_place_was_assessed(data: Data) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    never = data.publish({"id-1": None})
    for answer in (DateNight.NO, DateNight.NOT_ASSESSED):
        data.date_night(answer, reviews=1)
        assert data.publish({"id-1": None}) == never
    assert never[0]["date_night"] is None


def test_a_hawker_place_never_has_the_date_night_tag(data: Data) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    data.date_night(DateNight.YES, reviews=2)
    [place] = data.publish()
    assert (place["place_type"], place["date_night"]) == ("Hawker", None)


def test_a_place_with_no_date_night_answer_is_named(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row(categories=["Thai restaurant"]))
    data.publish({"id-1": None})
    assert "Places with no date night answer: 1 (Test Noodles)." in capsys.readouterr().out
    data.date_night(DateNight.NOT_ASSESSED)  # it was a Hawker place, but its type was corrected
    data.publish({"id-1": None})
    assert "Places with no date night answer: 1 (Test Noodles)." in capsys.readouterr().out
    data.date_night(DateNight.NO)
    data.publish({"id-1": None})
    assert "Places with no date night answer: 0." in capsys.readouterr().out
    data.publish()  # a Hawker place needs none
    assert "Places with no date night answer: 0." in capsys.readouterr().out


def dish(
    name: str, printed: str, nett: str, estimated: bool = False, description: str | None = None
) -> Dish:
    without = Decimal(printed) if estimated else None
    return Dish(name, DishType.MAIN, (), Decimal(printed), Decimal(nett), without, description)


def test_publishes_one_nett_price_a_dish_and_a_spend_band(data: Data) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED, collected="2026-12-23")
    data.menu(
        Menu(
            (dish("Laksa", "10.01", "12.00", True, "Prawns in spicy broth"),),
            Charges.ESTIMATED, "2026-08-31", None,
        ),  # fmt: skip
        Spend("$10–20", Decimal("13.57"), Source.MENU, estimated=True, may_have_changed=True),
    )
    [place] = data.publish()
    assert place["menu"] == {
        "dishes": [
            {
                "name": "Laksa",
                "description": "Prawns in spicy broth",
                "type": "Main",
                "nett_price": 12.0,
                "estimated": True,
            }
        ],
        "charges": "Charges estimated",
        "photo_posted": "2026-08-31",
        "website": None,
        "promotions": [],
        "updated": "2026-12-23",  # when its photos were collected, not when they were read
    }
    assert place["spend"] == {
        "band": "$10–20",
        "estimated": True,
        "source": "From menu",
        "may_have_changed": True,
        "updated": "2026-12-23",
    }
    assert problems(data.output.parent) == []
    published = data.output.read_text()
    assert "10.01" not in published and "13.57" not in published


def test_a_website_menu_has_its_link_the_day_it_was_read_and_promotions(data: Data) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED, collected="2026-12-23")
    promotions = (
        Promotion(dish("Lunch Set", "20.02", "24.00"), "2026-11-28"),
        Promotion(dish("Festive Set", "30.03", "36.00", True), None),
    )
    site = "https://example.com/"
    data.menu(Menu((dish("Laksa", "10", "11.99"),), Charges.ADDED, None, site, promotions))
    found = data.publish()[0]["menu"]
    assert (found["website"], found["updated"]) == (site, "2026-12-24")
    assert found["promotions"] == [
        {
            "name": "Lunch Set", "description": None,
            "nett_price": 24.0, "estimated": False, "month": "2026-11",
        },
        {
            "name": "Festive Set", "description": None,
            "nett_price": 36.0, "estimated": True, "month": None,
        },
    ]  # fmt: skip
    assert problems(data.output.parent) == []


def test_no_menu_found_is_not_the_same_as_never_looking(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    [place] = data.publish()
    assert (place["menu"], place["spend"]) == (None, None)
    assert "Menus at 1 place: Test Noodles" in capsys.readouterr().out

    data.menu(None)
    [place] = data.publish()
    assert (place["menu"]["dishes"], place["menu"]["updated"]) == ([], "2026-12-24")
    assert (place["spend"]["band"], place["spend"]["source"]) == (None, None)
    assert "Menus at" not in capsys.readouterr().out


def test_photos_collected_after_menus_were_read_do_not_make_the_menu_newer(data: Data) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED, collected="2027-01-05")
    data.menu(Menu((dish("Laksa", "10", "10"),), Charges.NETT, "2026-12-01", None))
    assert data.publish()[0]["menu"]["updated"] == "2026-12-24"


def test_spend_from_google_is_as_old_as_the_listing(data: Data) -> None:
    data.listings(row())  # collected on 23 December
    data.menu(None, Spend("$10–20", Decimal(15), Source.GOOGLE, False, False))
    [place] = data.publish()
    assert (place["spend"]["updated"], place["menu"]["updated"]) == ("2026-12-23", "2026-12-24")


def test_says_how_many_reviews_have_no_label_and_where(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row())
    data.reviews(Label.COUNTED)
    new = Review("new", "id-1", "2026-12-22", 1, "TEXT", "", "en", ())
    ReviewStore(data.database).save_reviews([new])
    data.publish()
    assert "Reviews with no label: 1 (Test Noodles)" in capsys.readouterr().out


def test_new_cuisines_are_listed_for_checking(
    data: Data, capsys: pytest.CaptureFixture[str]
) -> None:
    data.listings(row(categories=["Basque restaurant"]))
    assert data.publish()[0]["cuisines"] == ["Basque"]
    assert "Basque (Test Noodles)" in capsys.readouterr().out


def test_closed_businesses_are_left_out(data: Data) -> None:
    data.listings(row(), row(place_id="id-2", status="CLOSED"))
    places = data.publish({"id-1": None, "id-2": None})
    assert [place["id"] for place in places] == ["id-1"]


def test_a_place_with_no_listing_stops_the_run_and_keeps_the_old_file(data: Data) -> None:
    data.listings(row())
    data.publish()
    before = data.output.read_text()
    with pytest.raises(SystemExit, match="id-9"):
        data.publish({"id-9": None})
    assert data.output.read_text() == before


def test_a_listing_stored_before_dates_were_kept_stops_the_run(data: Data) -> None:
    data.listings(row())
    with sqlite3.connect(data.database) as database:
        database.execute("UPDATE listings SET data = json_remove(data, '$.collected')")
    with pytest.raises(SystemExit, match="id-1"):
        data.publish()


@pytest.mark.parametrize(
    ("name", "address", "expected"),
    [
        # Google writes the name after the unit number.
        ("Tian", "1 St, #B1 - 03 Tian, A Tower, Singapore 0", "1 St, #B1 - 03, A Tower, Singapore 0"),
        ("Tian", "1 St, Tian, Singapore 0", "1 St, Singapore 0"),
        ("Tian @ A, B", "1 St, Level 6 Tian @ A, B, Singapore 0", "1 St, Level 6, Singapore 0"),
        ("Tian", "1 Tian Road, Singapore 0", "1 Tian Road, Singapore 0"),
        # The name holds the only unit number, so it stays.
        ("Tian 02-83", "7 Rd, Tian 02-83, Singapore 0", "7 Rd, Tian 02-83, Singapore 0"),
        ("BLVD", "8 Rd, #1 BLVD, 018981", "8 Rd, #1, 018981"),
    ],
)
def test_the_address_does_not_repeat_the_name(
    data: Data, name: str, address: str, expected: str
) -> None:
    data.listings(row(title=name, address=address))
    assert data.publish()[0]["address"] == expected


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("1 Kadayanallur St, #01-10/11, Maxwell Food Centre, Singapore 069184", "#01-10/11"),
        ("18 Raffles Quay, Stall 5 & 6, Lau Pa Sat, Singapore 048582", "Stall 5 & 6"),
        ("Raffles Quay, Stall #25 18, Singapore 048582", "Stall #25"),
        ("1 Kadayanallur St, #01 26, Singapore 069184", "#01 26"),
        ("Kadayanallur St, #01-K1, Next to Maxwell MRT Exit 2", "#01-K1"),
        ("7 Wallich St, #B2 - 22 / 23 / 24, Singapore 078884", "#B2 - 22 / 23 / 24"),
        ("181 S Bridge Rd, #01-05 & #K1-04, Singapore 058743", "#01-05 & #K1-04"),
        ("1 Kadayanallur St, Unit No. 01-33, Singapore 069184", "01-33"),
        ("7 Wallich St, B2-33, Guoco Tower, Singapore 078884", "B2-33"),
        ("8 Club St, #01-06 Mercure, Singapore 069472", "#01-06"),
        # Not unit numbers
        ("42-44 Boat Quay, Singapore 049831", None),
        ("4-5 Lor Telok, Singapore 049018", None),
        ("27 Boon Tat St, #01, Singapore 069623", None),  # a floor
        ("24 Robinson Rd, Singapore 048545", None),
    ],
)
def test_reads_the_unit_number_from_the_address(
    data: Data, address: str, expected: str | None
) -> None:
    data.listings(row(title="Tian", address=address))
    assert data.publish()[0]["unit_number"] == expected
