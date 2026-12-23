"""Compares two lists of dishes and prices from the same menu.

Used to mark the AI against a known menu, and to compare two AIs that read the same photo.
"""

import re
from collections.abc import Sequence
from decimal import Decimal
from difflib import SequenceMatcher

from nettworth.menus import same_dish

ALIKE = 0.6  # how similar two names must be, from 0 to 1, to be the same dish read differently

Priced = tuple[str, Decimal]  # a dish's name and printed price
# The same dish in both lists. None means the other list does not have it.
Pair = tuple[Priced | None, Priced | None]


def pair_dishes(first: Sequence[Priced], second: Sequence[Priced]) -> list[Pair]:
    """Match each dish in one list with at most one in the other, by name only.

    Prices are never used to match, or two lists would look more alike than they are. Dishes with
    the same words are matched first. The rest are matched from the most alike name down, and
    equally alike names by their place in the list: "Rojak (1)" goes with "Rojak (Small)".
    """
    likeness = [
        (_likeness(a[0], b[0]), -abs(i - j), -i, -j)
        for i, a in enumerate(first)
        for j, b in enumerate(second)
    ]
    match: dict[int, int] = {}
    taken: set[int] = set()
    for alike, _, minus_i, minus_j in sorted(likeness, reverse=True):
        i, j = -minus_i, -minus_j
        if alike >= ALIKE and i not in match and j not in taken:
            match[i] = j
            taken.add(j)
    pairs: list[Pair] = [
        (dish, second[match[i]] if i in match else None) for i, dish in enumerate(first)
    ]
    return pairs + [(None, dish) for j, dish in enumerate(second) if j not in taken]


def same_price(pair: Pair) -> bool:
    first, second = pair
    return first is not None and second is not None and first[1] == second[1]


def share_same(pairs: Sequence[Pair]) -> float:
    """The share of dishes with the same price in both lists.

    A dish that only one list has counts against it: a missed or invented dish is an error too.
    """
    return sum(map(same_price, pairs)) / len(pairs) if pairs else 0.0


def _likeness(first: str, second: str) -> float:
    if same_dish(first) == same_dish(second):
        return 2.0  # always before names that are only alike
    return SequenceMatcher(None, _plain(first), _plain(second), autojunk=False).ratio()


def _plain(name: str) -> str:
    return " ".join(re.findall(r"\w+", name.casefold()))
