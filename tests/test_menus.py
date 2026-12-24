"""Seam 13: the menu rules: which photos are used, and what each dish costs nett (spec 6.5)."""

from decimal import Decimal
from pathlib import Path

import pytest

from nettworth.menus import (
    Charges, DishType, Menu, PhotoReading, PricedItem, Stated, build_menu,
    build_online_menu, load_rates,
)  # fmt: skip
from nettworth.place_type import PlaceType

RATES = load_rates(Path(__file__).parent.parent / "charges.yaml")  # the real rates


def photo(
    *items: tuple[str, str], stated: Stated = Stated.NOTHING, service: str | None = None
) -> PhotoReading:
    return PhotoReading(
        tuple(PricedItem(name, DishType.MAIN, (), Decimal(price)) for name, price in items),
        stated,
        Decimal(service) if service else None,
    )


THREE = (("Laksa", "10.00"), ("Satay", "8.00"), ("Mee Siam", "6.00"))


def menu(*photos: tuple[str | None, PhotoReading], kind: PlaceType = PlaceType.RESTAURANT) -> Menu:
    built = build_menu(photos, kind, RATES)
    assert built
    return built


def printed(built: Menu) -> dict[str, str]:
    return {dish.name: str(dish.printed) for dish in built.dishes}


@pytest.mark.parametrize(
    ("stated", "service", "kind", "nett", "charges"),
    [
        (Stated.NETT, None, PlaceType.RESTAURANT, "10.00", Charges.NETT),
        (Stated.ADDED, None, PlaceType.RESTAURANT, "11.99", Charges.ADDED),  # "++"
        (Stated.ADDED, "10", PlaceType.RESTAURANT, "11.99", Charges.ADDED),
        (Stated.ADDED, "5", PlaceType.RESTAURANT, "11.45", Charges.ADDED),  # 11.445 rounds up
        (Stated.SERVICE, None, PlaceType.CAFE, "11.00", Charges.SERVICE_ADDED),  # no GST on top
        (Stated.SERVICE, "5", PlaceType.CAFE, "10.50", Charges.SERVICE_ADDED),
        (Stated.GST, None, PlaceType.CAFE, "10.90", Charges.GST_ADDED),
        (Stated.NOTHING, None, PlaceType.HAWKER, "10.00", Charges.ASSUMED_NETT),
        (Stated.NOTHING, None, PlaceType.RESTAURANT, "11.99", Charges.ESTIMATED),
        (Stated.NOTHING, None, PlaceType.BAR, "11.99", Charges.ESTIMATED),
        (Stated.NOTHING, None, PlaceType.CAFE, "11.99", Charges.ESTIMATED),
        (Stated.ADDED, None, PlaceType.HAWKER, "11.99", Charges.ADDED),
    ],
)
def test_every_row_of_the_charges_table_for_a_ten_dollar_dish(
    stated: Stated, service: str | None, kind: PlaceType, nett: str, charges: Charges
) -> None:
    built = menu(("2026-12-01", photo(*THREE, stated=stated, service=service)), kind=kind)
    assert (str(built.dishes[0].nett), built.charges) == (nett, charges)
    assert str(built.dishes[0].printed) == "10.00"


def test_only_an_estimate_also_keeps_the_price_without_charges() -> None:
    unclear = menu(("2026-12-01", photo(*THREE)))
    clear = menu(("2026-12-01", photo(*THREE, stated=Stated.ADDED)))
    assert str(unclear.dishes[0].nett_without_charges) == "10.00"
    assert clear.dishes[0].nett_without_charges is None


def test_uses_the_newest_photo_with_three_prices_and_others_within_90_days_of_it() -> None:
    built = menu(
        ("2026-12-20", photo(("Special", "9.00"))),  # too few to be the main photo, but close
        ("2026-12-01", photo(*THREE)),
        ("2026-09-02", photo(("Rojak", "5.00"))),  # 90 days before
        ("2026-09-01", photo(("Too Old", "5.00"))),  # 91 days before
    )
    assert set(printed(built)) == {"Special", "Laksa", "Satay", "Mee Siam", "Rojak"}
    assert built.photo_posted == "2026-12-01"


def test_a_dish_seen_twice_takes_the_newest_price() -> None:
    built = menu(
        ("2026-11-01", photo(("LAKSA ", "9.00"), ("Rojak", "5.00"), ("Satay", "7.00"))),
        ("2026-12-01", photo(*THREE)),
    )
    assert printed(built) == {
        "Laksa": "10.00", "Satay": "8.00", "Mee Siam": "6.00", "Rojak": "5.00",
    }  # fmt: skip


def laksa(price: str, *others: str) -> PhotoReading:
    """A photo with Laksa at this price, and this many other dishes."""
    return photo(("Laksa", price), *((f"Dish {name}", "5.00") for name in others))


@pytest.mark.parametrize(
    ("newest_first", "expected"),
    [
        ([laksa("8.80", *"abcd"), laksa("8.60", *"ab"), laksa("8.60", *"ab")], "8.60"),  # most
        ([laksa("8.80", *"ab"), laksa("8.60", *"abcd")], "8.60"),  # tied: the closer photo
        ([laksa("8.80", *"ab"), laksa("8.60", *"ab")], "8.80"),  # tied again: the newest
    ],
)
def test_photos_that_disagree_use_the_price_most_of_them_show(
    newest_first: list[PhotoReading], expected: str
) -> None:
    days = ("2026-12-12", "2026-12-01", "2026-11-20")
    assert printed(menu(*zip(days, newest_first)))["Laksa"] == expected


def test_a_tied_price_comes_from_the_photo_other_photos_contradict_less() -> None:
    built = menu(
        ("2026-12-12", photo(("Laksa", "1.70"), ("Tart", "3.90"), ("Pie", "4.00"), ("Bun", "1"))),
        ("2026-12-01", photo(("Laksa", "2.70"), ("Tart", "3.80"), ("Pie", "4.00"))),
        ("2026-11-20", photo(("Tart", "3.80"), ("Pie", "4.00"), ("Egg", "1.00"))),
    )  # the newest photo shows more prices, but the others outvote its Tart
    assert printed(built)["Laksa"] == "2.70"


def test_a_website_page_that_changed_last_wins_however_many_disagree() -> None:
    pages = [("2026-12-01", laksa("9.00", *"ab"))]
    pages += [(f"2026-11-0{day}", laksa("8.00", *"cdefgh")) for day in (1, 2)]
    built = build_online_menu(pages, "https://cafe.example", PlaceType.CAFE, RATES)
    assert built and printed(built)["Laksa"] == "9.00"


@pytest.mark.parametrize("again", ["Pork (1kg) Roasted", "1kg roasted pork", "ROASTED  PORK, 1KG"])
def test_the_same_words_in_another_order_are_the_same_dish(again: str) -> None:
    built = menu(
        ("2026-12-01", photo(("Roasted Pork (1kg)", "48.00"), *THREE)),
        ("2026-11-01", photo((again, "44.00"), ("Roasted Pork (2kg)", "90.00"))),
    )
    assert len(built.dishes) == 5
    assert printed(built)["Roasted Pork (1kg)"] == "48.00"


def test_a_choice_of_two_meats_is_not_the_dish_with_both() -> None:
    either, both = "Chicken + Char Siew/Roasted Pork", "Chicken + Char Siew + Roasted Pork"
    built = menu(("2026-12-01", photo((either, "18.00"), (both, "22.00"), ("Rice", "1.00"))))
    assert printed(built) == {either: "18.00", both: "22.00", "Rice": "1.00"}


def test_names_in_other_scripts_are_told_apart() -> None:
    built = menu(("2026-12-01", photo(("鸡饭", "5.00"), ("鸭饭", "6.00"), ("面", "4.00"))))
    assert len(built.dishes) == 3


def test_undated_photos_are_used_only_when_no_dated_one_has_three_prices() -> None:
    undated = photo(("Old A", "1.00"), ("Old B", "2.00"), ("Old C", "3.00"))
    dated = menu((None, undated), ("2026-12-01", photo(*THREE)))
    assert "Old A" not in printed(dated)

    fallback = menu((None, undated), ("2026-12-01", photo(("Special", "9.00"))))
    assert set(printed(fallback)) == {"Old A", "Old B", "Old C"}
    assert fallback.photo_posted is None


def test_no_photo_with_three_prices_means_no_menu() -> None:
    two = photo(("Laksa", "10.00"), ("Satay", "8.00"))
    assert build_menu([("2026-12-01", two), (None, two)], PlaceType.CAFE, RATES) is None


def test_charges_can_be_stated_on_another_page_and_the_newest_statement_wins() -> None:
    built = menu(
        ("2026-12-01", photo(*THREE)),
        ("2026-11-20", photo(stated=Stated.NETT)),
        ("2026-11-10", photo(stated=Stated.ADDED)),
    )
    assert built.charges is Charges.NETT


def test_a_website_menu_combines_its_pages_and_keeps_the_link() -> None:
    drinks = photo(("Kopi", "2.00"), stated=Stated.ADDED)
    built = build_online_menu(
        [(None, photo(*THREE)), (None, drinks)], "https://cafe.example", PlaceType.CAFE, RATES
    )
    assert built and built.website == "https://cafe.example" and built.photo_posted is None
    assert len(built.dishes) == 4 and built.charges is Charges.ADDED


def test_a_website_with_too_few_prices_has_no_menu() -> None:
    few = photo(("Kopi", "2.00"))
    assert build_online_menu([(None, few)], "https://cafe.example", PlaceType.CAFE, RATES) is None
