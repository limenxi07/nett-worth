import pytest

from nettworth.aircon import Aircon, AirconAnswer, Evidence, decide_aircon

YES, NO, PARTIAL, UNKNOWN = Aircon.YES, Aircon.NO, Aircon.PARTIAL, Aircon.UNKNOWN


def undated(*values: Aircon) -> list[Evidence]:
    """Evidence that the rule about the newest pieces does not apply to."""
    return [Evidence(None, value) for value in values]


def by_date(*values: Aircon) -> list[Evidence]:
    """Evidence from oldest to newest, one a day."""
    return [Evidence(f"2026-12-{day:02}", value) for day, value in enumerate(values, start=1)]


def answer(reviews: list[Evidence], photos: list[Evidence]) -> Aircon:
    return decide_aircon(reviews, photos).answer


@pytest.mark.parametrize("value", [YES, NO, PARTIAL])
def test_one_piece_of_evidence_is_enough(value: Aircon) -> None:
    assert decide_aircon(undated(value), []) == AirconAnswer(value, reviews=1, photos=0)
    assert decide_aircon([], undated(value)) == AirconAnswer(value, reviews=0, photos=1)


def test_no_evidence_is_unknown() -> None:
    assert answer([], []) == UNKNOWN


def test_two_pieces_that_conflict_are_unknown() -> None:
    assert answer(undated(YES), undated(NO)) == UNKNOWN


def test_reviews_and_photos_that_say_nothing_are_not_evidence() -> None:
    found = decide_aircon(undated(YES, UNKNOWN), undated(UNKNOWN))
    assert found == AirconAnswer(YES, reviews=1, photos=0)


def test_exactly_80_percent_agreement_is_enough() -> None:
    assert answer(undated(YES, YES, YES, YES, NO), []) == YES


def test_under_80_percent_agreement_is_unknown() -> None:
    assert answer(undated(YES, YES, YES, NO), []) == UNKNOWN


def test_reviews_and_photos_that_disagree_are_unknown_even_at_80_percent() -> None:
    assert answer(undated(*[YES] * 8), undated(NO, NO)) == UNKNOWN
    assert answer(undated(NO), undated(*[YES] * 9)) == UNKNOWN


def test_a_room_and_outdoor_seats_do_not_conflict() -> None:
    assert answer(undated(YES), undated(PARTIAL)) == PARTIAL
    assert answer(undated(YES, YES), undated(PARTIAL, PARTIAL, YES)) == PARTIAL


def test_one_partial_among_many_yes_is_still_yes() -> None:
    assert answer(undated(*[YES] * 9, PARTIAL), []) == YES


def test_no_and_partial_do_conflict() -> None:
    assert answer(undated(NO, PARTIAL), []) == UNKNOWN


def test_newly_installed_aircon_shows_once_the_newest_3_pieces_agree() -> None:
    old = by_date(*[NO] * 10)
    assert answer([*old, *[Evidence("2026-12-20", YES)] * 2], []) == NO  # 10 of 12 still say No
    assert answer([*old, *[Evidence("2026-12-20", YES)] * 3], []) == YES


def test_the_newest_3_can_be_a_mix_of_reviews_and_photos_and_beat_a_disagreement() -> None:
    photos = [Evidence("2026-12-20", YES), Evidence("2026-12-21", YES)]
    assert answer([*by_date(NO, NO), Evidence("2026-12-19", YES)], photos) == YES


def test_aircon_that_was_removed_shows_too() -> None:
    assert answer(by_date(YES, YES, YES, YES, NO, NO, NO), []) == NO


def test_newer_photos_of_the_room_do_not_hide_older_mentions_of_outdoor_seats() -> None:
    assert answer(by_date(NO, PARTIAL, PARTIAL, YES, YES, YES), []) == PARTIAL


def test_pieces_from_the_same_day_as_the_third_newest_must_agree_too() -> None:
    same_day = [Evidence("2026-12-20", value) for value in (NO, YES, YES, YES)]
    assert answer(same_day, []) == UNKNOWN


def test_undated_photos_are_never_the_newest() -> None:
    assert answer(by_date(NO, NO), undated(YES, YES, YES)) == UNKNOWN


@pytest.mark.parametrize("default", [YES, NO])
def test_the_default_for_the_building_is_used_without_evidence_or_when_it_conflicts(
    default: Aircon,
) -> None:
    assert decide_aircon([], [], default) == AirconAnswer(default, reviews=0, photos=0)
    assert decide_aircon(undated(YES), undated(NO), default).answer == default


@pytest.mark.parametrize(("default", "other"), [(YES, NO), (NO, YES), (NO, PARTIAL)])
def test_one_piece_cannot_contradict_the_default_but_two_can(
    default: Aircon, other: Aircon
) -> None:
    assert decide_aircon([], undated(other), default).answer == default
    assert decide_aircon(undated(other), undated(other), default).answer == other


def test_one_mention_of_outdoor_seats_makes_a_mall_place_partial() -> None:
    assert decide_aircon(undated(PARTIAL), [], default=YES).answer == PARTIAL
