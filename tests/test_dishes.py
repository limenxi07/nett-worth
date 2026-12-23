"""Seam 17: the dish rules. Which dishes to order, and which to skip (spec, story 3)."""

import pytest

from nettworth.dishes import DishLists, Opinion, choose_dishes, one_opinion_each, rename

GOOD, MIXED, BAD = Opinion.POSITIVE, Opinion.NEUTRAL, Opinion.NEGATIVE


def reviews(dish: str, good: int = 0, mixed: int = 0, bad: int = 0) -> list[dict[str, Opinion]]:
    """One review for each opinion of the dish."""
    return [{dish: opinion} for opinion in [GOOD] * good + [MIXED] * mixed + [BAD] * bad]


@pytest.mark.parametrize(
    ("good", "mixed", "bad", "listed"),
    [
        (2, 0, 0, "neither"),  # only 2 reviewers
        (3, 0, 0, "order"),
        (7, 0, 3, "order"),  # exactly 70%
        (69, 0, 31, "neither"),  # just under 70%
        (3, 97, 0, "order"),  # neutral mentions do not count against a dish
        (2, 8, 0, "neither"),  # nor do they count towards the 3 reviewers
        (0, 0, 2, "neither"),  # only 2 reviewers
        (0, 0, 3, "skip"),
        (2, 0, 2, "skip"),  # exactly 50%
        (2, 9, 2, "skip"),
        (51, 0, 49, "neither"),  # just under 50%
        (0, 3, 0, "neither"),
    ],
)
def test_the_share_of_clear_opinions_decides_the_list(
    good: int, mixed: int, bad: int, listed: str
) -> None:
    lists = choose_dishes(reviews("Laksa", good, mixed, bad))
    assert lists.order == (("Laksa",) if listed == "order" else ())
    assert lists.skip == (("Laksa",) if listed == "skip" else ())


def test_each_list_has_the_5_most_mentioned_dishes_first() -> None:
    liked = [r for n in range(3, 9) for r in reviews(f"Good {n}", good=n)]
    disliked = [r for n in range(3, 9) for r in reviews(f"Bad {n}", bad=n)]
    lists = choose_dishes(liked + disliked)
    assert lists.order == ("Good 8", "Good 7", "Good 6", "Good 5", "Good 4")
    assert lists.skip == ("Bad 8", "Bad 7", "Bad 6", "Bad 5", "Bad 4")


def test_dishes_mentioned_equally_often_are_in_alphabetical_order() -> None:
    lists = choose_dishes(reviews("Satay", good=3) + reviews("Laksa", good=3))
    assert lists.order == ("Laksa", "Satay")


def test_a_review_that_mentions_no_dish_changes_nothing() -> None:
    assert choose_dishes([{}, {}, {}]) == DishLists((), ())


def test_a_reviewer_counts_once_for_a_dish_however_often_they_mention_it() -> None:
    said = [("Laksa", GOOD), ("Laksa", GOOD), ("Satay", GOOD), ("Satay", BAD), ("Kopi", BAD)]
    assert one_opinion_each(said) == {"Laksa": GOOD, "Satay": MIXED, "Kopi": BAD}


def test_the_same_name_in_different_capitals_is_one_dish() -> None:
    lists = choose_dishes([{"Fish Soup": GOOD}, {"fish soup": GOOD}, {"Fish soup": GOOD}])
    assert lists.order == ("Fish Soup",)


def test_one_reviewer_using_different_capitals_still_counts_once() -> None:
    assert one_opinion_each([("Laksa", GOOD), ("laksa", BAD)]) == {"Laksa": MIXED}


def test_renaming_joins_a_repeated_dish_and_still_counts_each_reviewer_once() -> None:
    names = {"Thunder Tea Rice": "Lei Cha"}
    reviews = [
        {"Thunder Tea Rice": GOOD, "Tofu": BAD},
        {"Lei Cha": GOOD, "Thunder Tea Rice": GOOD},
        {"thunder tea rice": GOOD, "Lei Cha": BAD},
    ]
    assert rename(reviews, names) == [
        {"Lei Cha": GOOD, "Tofu": BAD},
        {"Lei Cha": GOOD},
        {"Lei Cha": MIXED},
    ]
