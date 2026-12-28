"""Seam: the CDC voucher rules, given a place, the official list and what reviews say."""

from datetime import date

import pytest

from nettworth.cdc_vouchers import Answer, Merchant, VoucherAnswer, decide_vouchers, on_list
from nettworth.review_topics import Vouchers

TODAY = date(2026, 12, 28)
CHECKED = "2026-12-24"
YES, NO = Vouchers.ACCEPTED, Vouchers.NOT_ACCEPTED
NOT_FOUND = VoucherAnswer(Answer.NOT_FOUND, 0, CHECKED)


def listed(
    name: str,
    merchant: str,
    units: tuple[str | None, str | None] = (None, None),
    postal_codes: tuple[str | None, str] = ("069184", "069184"),
    centre: str | None = None,
) -> bool:
    """Whether a place is on a list that has only this merchant. The place's side comes first."""
    merchants = [Merchant(merchant, postal_codes[1], units[1])]
    return on_list(name, postal_codes[0], units[0], centre, merchants)


def test_the_same_name_at_the_same_postal_code_matches() -> None:
    assert listed("Lao Ban Soya Beancurd", "LAO BAN SOYA BEANCURD")


@pytest.mark.parametrize("postal_code", ["069111", None])
def test_another_or_no_postal_code_never_matches(postal_code: str | None) -> None:
    assert not listed("Mad Roaster", "MAD ROASTER", postal_codes=(postal_code, "069184"))


def test_names_must_be_at_least_85_percent_alike() -> None:
    # By hand: twice the letters in common, out of the letters in both. 2 x 17 / 40 is 85%.
    assert listed("abcdefghijklmnopq123", "abcdefghijklmnopq789")
    assert not listed("abcdefghijklmnop1234", "abcdefghijklmnop5678")  # 2 x 16 / 40 is 80%


@pytest.mark.parametrize(
    ("name", "merchant"),
    [
        ("Poh Guan Bakery", "POH GUAN BAKERY PTE LTD"),
        ("Mei", "MEI PTE.LTD."),
        ("Fortune Popiah (Maxwell)", "FORTUNE POPIAH MAXWELL"),
        ("Poh Guan Bakery", "POH GUAN BAKERY PTE. LTD."),
        ("Poh Guan Bakery", "POH GUAN BAKERY PRIVATE LIMITED"),
        ("Rojak · Popiah & Cockle (#01-56)", "ROJAK. POPIAH & COCKLE"),
        ("S.M.H Hot and Cold Drinks", "SMH HOT & COLD DRINKS"),
        ("Jia Le Jia 佳乐家", "JIA LE JIA"),  # the list has no Chinese
        ("Café Tony’s", "CAFE TONY'S"),
        ("Coffee Queen", "COFFEE QUEEN - MAXWELL"),
        ("Munchi Pancakes @ Maxwell Food Centre", "MUNCHI PANCAKES (MAXWELL)"),
        ("Uncle Louis Famous Chicken Rice Maxwell Food Centre", "UNCLE LOUIS FAMOUS CHICKEN RICE"),
    ],
)
def test_words_that_do_not_name_the_place_are_ignored(name: str, merchant: str) -> None:
    assert listed(name, merchant, centre="Maxwell Food Centre")


@pytest.mark.parametrize(
    "name", ["日日茶", "@Thai Station 42", "(631) River Valley", "Maxwell Food Centre", "#01-02"]
)
def test_a_name_made_only_of_such_words_is_not_emptied(name: str) -> None:
    """Two names with nothing left would be exactly alike."""
    assert not listed(name, "PTE LTD", centre="Maxwell Food Centre")
    assert not listed(name, "@CELLULAR", centre="Maxwell Food Centre")


def test_a_different_unit_number_is_a_different_stall() -> None:
    """These two stalls are neighbours, and their names are 89% alike."""
    names = ("Tian Tian Hainanese Chicken Rice", "AH TAI HAINANESE CHICKEN RICE")
    assert not listed(*names, units=("#01-10/11", "#01-07"))


@pytest.mark.parametrize(
    ("name", "merchant"),
    [
        ("Nylon Coffee SG", "NYLON COFFEE ROASTERS"),  # 78% alike
        ("Po’s Muah Chee by TauNai", "PO'S MUAH CHEE"),  # one contains the other
        ("Flakyhaus", "FLAKYHAUS TOWNER ROAD"),
        ("TuanTuanYuanYuan", "TUAN TUAN YUAN YUAN DESSERTS"),  # whatever the spaces
    ],
)
def test_the_same_unit_number_allows_a_less_similar_name(name: str, merchant: str) -> None:
    assert listed(name, merchant, units=("#01-40", "#01-40"))
    assert not listed(name, merchant, units=("#01-40", None))
    assert not listed(name, merchant, units=(None, None))
    assert not listed(name, merchant, units=("#01-40", "#01-41"))


@pytest.mark.parametrize(
    ("name", "merchant"),
    [
        ("Soon Lee Vegetarian", "SOON LEE YOU TIAO"),  # 67% alike, so perhaps a new tenant
        ("Kopi", "KOPITIAM WESTERN GRILL"),  # too short to say which place it is
    ],
)
def test_the_same_unit_number_is_not_enough_alone(name: str, merchant: str) -> None:
    assert not listed(name, merchant, units=("#01-09", "#01-09"))


def test_a_unit_number_that_only_one_side_has_is_ignored() -> None:
    names = ("Marina South Delicious Food", "MARINA SOUTH DELICIOUS FOOD")
    assert listed(*names, units=(None, "#01-35"))
    assert listed(*names, units=("#01-35", None))


@pytest.mark.parametrize(
    ("google", "official"),
    [
        ("#01-28", "#01-028"),
        ("Stall #100", "#01-100"),  # some signs do not give the floor
        ("Stall 25", "#01-25"),
        ("#02-57B", "#02-57"),
        ("01-66", "#01-66"),
        ("#01-10/11", "#01-11"),  # one stall can have two units
        ("Stall 5 & 6", "#01-06"),
        ("#01-05 & #K1-04", "#K1-04"),
        ("#B1 - 03", "#B1-03"),
        ("#01-K1", "#01-K01"),
        ("#01-NIL", "#01-28"),  # says only that there is none
        ("#01 26", "#01-26"),
        ("#01-K2", "#01-K2"),
        ("#B1-ST10", "#B1-ST10"),
        ("#01-28", "#01-NA"),  # the official list has a few with no number
    ],
)
def test_the_same_unit_can_be_written_in_several_ways(google: str, official: str) -> None:
    assert listed("Test Noodles", "TEST NOODLES", units=(google, official))


@pytest.mark.parametrize(
    ("google", "official"),
    [("#01-28", "#02-28"), ("#B1-03", "#01-03"), ("Stall 25", "#01-26"), ("#01-K2", "#01-02"), ("#B1-ST10", "#B1-10"), ("#01-S2", "#01-S9"), ("#01-MR2", "#01-MR4")],
)
def test_other_floors_and_numbers_are_other_units(google: str, official: str) -> None:
    assert not listed("Test Noodles", "TEST NOODLES", units=(google, official))


def test_the_official_list_comes_before_reviews() -> None:
    found = decide_vouchers(True, CHECKED, [("2026-12-01", NO)], TODAY)
    assert found == VoucherAnswer(Answer.ON_LIST, 0, CHECKED)


@pytest.mark.parametrize(("said", "answer"), [(YES, Answer.REVIEWS_YES), (NO, Answer.REVIEWS_NO)])
def test_reviews_that_agree_give_their_count_and_latest_date(said: Vouchers, answer: Answer) -> None:
    reviews = [("2026-10-26", said), ("2026-11-02", said), ("2026-12-01", Vouchers.UNKNOWN)]
    found = decide_vouchers(False, CHECKED, reviews, TODAY)
    assert found == VoucherAnswer(answer, 2, "2026-11-02")


def test_reviews_that_disagree_do_not_count() -> None:
    reviews = [("2026-10-26", YES), ("2026-10-27", YES), ("2026-11-02", NO)]
    assert decide_vouchers(False, CHECKED, reviews, TODAY) == NOT_FOUND


def test_only_reviews_from_the_last_12_months_count() -> None:
    assert decide_vouchers(False, CHECKED, [("2025-12-27", YES)], TODAY) == NOT_FOUND
    found = decide_vouchers(False, CHECKED, [("2025-12-28", YES), ("2025-12-27", NO)], TODAY)
    assert found == VoucherAnswer(Answer.REVIEWS_YES, 1, "2025-12-28")


def test_nothing_known_is_never_called_not_accepted() -> None:
    assert decide_vouchers(False, CHECKED, [], TODAY) == NOT_FOUND
    assert not any("accept" in answer.lower() for answer in Answer)
