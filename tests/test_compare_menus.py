"""How two lists of dishes from the same menu are matched, which every menu score depends on."""

from decimal import Decimal

import pytest

from nettworth.compare_menus import Priced, pair_dishes, share_same

SMALL = {"Rojak": ("5", "8", "10"), "Laksa": ("6", "7", "9"), "Chai": ("4", "5", "6")}


def menu(**prices: str) -> list[Priced]:
    return [(name.replace("_", " "), Decimal(price)) for name, price in prices.items()]


def sized(dishes: list[str], sizes: tuple[str, ...]) -> list[Priced]:
    return [
        (f"{dish} ({size})", Decimal(price))
        for dish in dishes
        for size, price in zip(sizes, SMALL[dish], strict=True)
    ]


NAMED, NUMBERED = ("Small", "Medium", "Large"), ("1", "2", "3")


def test_numbered_sizes_match_named_ones_even_after_a_missed_dish() -> None:
    known = sized(["Rojak", "Laksa", "Chai"], NAMED)
    assert share_same(pair_dishes(known, sized(["Rojak", "Laksa", "Chai"], NUMBERED))) == 1
    assert share_same(pair_dishes(known, sized(["Laksa", "Chai"], NUMBERED))) == 6 / 9


def test_the_order_of_the_lists_does_not_matter() -> None:
    known, read = sized(["Rojak", "Laksa"], NAMED), sized(["Laksa", "Rojak"], NUMBERED)
    by_column = [read[i] for i in (0, 3, 1, 4, 2, 5)]
    assert share_same(pair_dishes(known, read)) == 1
    assert share_same(pair_dishes(known, by_column)) == 1


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Latte (Hot)", "Latte (Iced)"),
        ("Satay (6 pcs)", "Satay (12 pcs)"),
        ("Chicken Rice", "Duck Rice"),
        ("Carrot Cake (Black)", "Carrot Cake (White)"),
    ],
)
def test_different_dishes_with_the_same_price_are_not_the_same(one: str, other: str) -> None:
    price = Decimal(6)
    assert share_same(pair_dishes([(one, price)], [(other, price)])) == 0


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Soya Beancurd", "Soyabean Curd"),
        ("Roasted Pork (1kg)", "1kg Roasted Pork"),
        ("Kopi (S)", "Kopi (Small)"),
        ("Satay (6 pcs)", "Satay (6 pieces)"),
        ("Carrot Cake (Black) (Small)", "Black Carrot Cake (1)"),
        ("Laksa", "Laksa (Small)"),
    ],
)
def test_the_same_dish_written_differently_is_matched(one: str, other: str) -> None:
    price = Decimal(6)
    assert share_same(pair_dishes([(one, price)], [(other, price)])) == 1


def test_matching_never_looks_at_prices() -> None:
    assert share_same(pair_dishes(menu(Laksa="6", Satay="1"), menu(Laksa="1", Satay="6"))) == 0


def test_every_dish_appears_in_exactly_one_pair() -> None:
    known, read = sized(["Rojak", "Laksa"], NAMED), sized(["Laksa", "Chai"], NUMBERED)
    pairs = pair_dishes(known, read)
    assert [a for a, _ in pairs if a] == known
    assert sorted(b for _, b in pairs if b) == sorted(read)
