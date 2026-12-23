"""The dish rules: which dishes to order and which to skip (spec, story 3).

The AI only says which dishes each review mentions, and whether the reviewer liked them. The
lists are decided here, by rules that can be explained.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

FEWEST_REVIEWERS = 3
# Shares of the reviewers with a clear opinion. Neutral mentions are left out: only naming a dish
# says nothing for or against it.
ORDER_PERCENT = 70  # at least this share are positive
SKIP_PERCENT = 50  # at least this share are negative
MOST_LISTED = 5


class Opinion(StrEnum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


@dataclass(frozen=True)
class DishLists:
    """Names only. How often a dish is mentioned is internal: never shown or published.

    If both lists are empty, the place has "Not enough dish mentions".
    """

    order: tuple[str, ...]
    skip: tuple[str, ...]


def one_opinion_each(said: Iterable[tuple[str, Opinion]]) -> dict[str, Opinion]:
    """One review's opinion of each dish. Praise and complaint about the same dish is neutral."""
    opinions: dict[str, Opinion] = {}
    names: dict[str, str] = {}  # each dish as it was first written
    for name, opinion in said:
        dish = names.setdefault(name.casefold(), name)
        opinions[dish] = opinion if opinions.get(dish, opinion) is opinion else Opinion.NEUTRAL
    return opinions


def count_mentions(reviews: Iterable[Mapping[str, Opinion]]) -> dict[str, dict[Opinion, int]]:
    """How many reviews hold each opinion of each dish. Internal: never shown or published.

    Google lets a person review a place once, so each review is a different reviewer.
    """
    names: dict[str, str] = {}  # each dish as it was first written
    mentions: dict[str, dict[Opinion, int]] = {}
    for review in reviews:
        for name, opinion in review.items():
            dish = names.setdefault(name.casefold(), name)
            mentions.setdefault(dish, dict.fromkeys(Opinion, 0))[opinion] += 1
    return mentions


def rename(
    reviews: Iterable[Mapping[str, Opinion]], names: Mapping[str, str]
) -> list[dict[str, Opinion]]:
    """Use one name for each repeated dish. `names` maps a repeated name to the one to use."""
    use = {name.casefold(): chosen for name, chosen in names.items()}
    return [
        one_opinion_each((use.get(dish.casefold(), dish), said) for dish, said in review.items())
        for review in reviews
    ]


def choose_dishes(reviews: Iterable[Mapping[str, Opinion]]) -> DishLists:
    """Choose from the dishes each review mentions."""
    mentions = count_mentions(reviews)
    total = {dish: sum(counts.values()) for dish, counts in mentions.items()}
    clear = {dish: total[dish] - counts[Opinion.NEUTRAL] for dish, counts in mentions.items()}
    enough = [dish for dish in mentions if clear[dish] >= FEWEST_REVIEWERS]
    most_mentioned_first = sorted(enough, key=lambda dish: (-total[dish], dish))

    def listed(opinion: Opinion, percent: int) -> tuple[str, ...]:
        # Whole numbers, because 0.7 is not exact and could put 7 of 10 on the wrong side.
        chosen = [
            dish
            for dish in most_mentioned_first
            if mentions[dish][opinion] * 100 >= percent * clear[dish]
        ]
        return tuple(chosen[:MOST_LISTED])

    # No dish can be in both lists: 70% positive leaves at most 30% negative.
    return DishLists(
        order=listed(Opinion.POSITIVE, ORDER_PERCENT),
        skip=listed(Opinion.NEGATIVE, SKIP_PERCENT),
    )
