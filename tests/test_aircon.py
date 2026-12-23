import pytest

from nettworth.aircon import Aircon, AirconAnswer, decide_aircon

YES, NO, PARTIAL, UNKNOWN = Aircon.YES, Aircon.NO, Aircon.PARTIAL, Aircon.UNKNOWN


@pytest.mark.parametrize("value", [YES, NO, PARTIAL])
def test_two_agreeing_pieces_give_an_answer(value: Aircon) -> None:
    assert decide_aircon([value], [value]) == AirconAnswer(value, reviews=1, photos=1)


def test_no_evidence_or_one_piece_is_unknown() -> None:
    assert decide_aircon([], []).answer == UNKNOWN
    assert decide_aircon([YES], []).answer == UNKNOWN


def test_reviews_and_photos_that_say_nothing_are_not_evidence() -> None:
    assert decide_aircon([YES, UNKNOWN], [UNKNOWN]) == AirconAnswer(UNKNOWN, reviews=1, photos=0)


def test_exactly_80_percent_agreement_is_enough() -> None:
    assert decide_aircon([YES] * 4 + [NO], []).answer == YES


def test_under_80_percent_agreement_is_unknown() -> None:
    assert decide_aircon([YES] * 3 + [NO], []).answer == UNKNOWN


def test_reviews_and_photos_that_disagree_are_unknown_even_at_80_percent() -> None:
    assert decide_aircon([YES] * 8, [NO] * 2).answer == UNKNOWN
    assert decide_aircon([NO], [YES] * 9).answer == UNKNOWN


def test_a_hawker_centres_value_wins_and_evidence_is_still_counted() -> None:
    answer = decide_aircon([YES] * 3, [YES] * 2, centre=NO)
    assert answer == AirconAnswer(NO, reviews=3, photos=2)
