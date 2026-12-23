"""Compares two lists of dishes and prices from the same menu.

Used to mark the AI against a known menu, and to compare two AIs that read the same photo.
"""

import re
from collections.abc import Sequence
from decimal import Decimal
from difflib import SequenceMatcher

from nettworth.menus import same_dish

ALIKE = 0.8  # how similar two names must be, from 0 to 1, to be one name spelled differently

Priced = tuple[str, Decimal]  # a dish's name and printed price
# The same dish in both lists. None means the other list does not have it.
Pair = tuple[Priced | None, Priced | None]


def pair_dishes(first: Sequence[Priced], second: Sequence[Priced]) -> list[Pair]:
    """Match each dish in one list with at most one in the other, by name only.

    Prices are never used to match, or two lists would look more alike than they are.

    1. Match names with the same words: "1kg Roasted Pork" and "Roasted Pork (1kg)".
    2. For the rest, find dishes with almost the same name, leaving out the size or version in
       brackets. Then match their versions: "Rojak (1)" is the first size of "Rojak (Small)".
    """
    match: dict[int, int] = {}  # place in the first list -> place in the second
    for i, (name, _) in enumerate(first):
        for j, (other, _) in enumerate(second):
            if j not in match.values() and same_dish(name) == same_dish(other):
                match[i] = j
                break
    for versions, others in _same_names(_by_name(first), _by_name(second)):
        for place, (i, version) in enumerate(versions, 1):
            for other_place, (j, other_version) in enumerate(others, 1):
                free = i not in match and j not in match.values()
                if free and _same_version(version, place, other_version, other_place):
                    match[i] = j
    pairs: list[Pair] = [
        (dish, second[match[i]] if i in match else None) for i, dish in enumerate(first)
    ]
    return pairs + [(None, dish) for j, dish in enumerate(second) if j not in match.values()]


def same_price(pair: Pair) -> bool:
    first, second = pair
    return first is not None and second is not None and first[1] == second[1]


def share_same(pairs: Sequence[Pair]) -> float:
    """The share of dishes with the same price in both lists.

    A dish that only one list has counts against it: a missed or invented dish is an error too.
    """
    return sum(map(same_price, pairs)) / len(pairs) if pairs else 0.0


def show(dish: Priced | None, if_none: str) -> str:
    return f"{dish[0]} ${dish[1]:.2f}" if dish else if_none


# Every version of one dish: its place in the list, and what the last brackets say, or "".
Versions = list[tuple[int, str]]


def _by_name(dishes: Sequence[Priced]) -> dict[str, Versions]:
    """Group a list by dish name, without the size or version in the last brackets."""
    groups: dict[str, Versions] = {}
    for i, (full_name, _) in enumerate(dishes):
        found = re.fullmatch(r"(.+?)\s*\(([^()]*)\)\s*", full_name)
        name, version = found.groups() if found else (full_name, "")
        groups.setdefault(" ".join(re.findall(r"\w+", name.casefold())), []).append((i, version.casefold().strip()))
    return groups


def _same_names(
    first: dict[str, Versions], second: dict[str, Versions]
) -> list[tuple[Versions, Versions]]:
    """The dishes in both lists, most alike first, using each dish at most once."""
    likeness = sorted(
        ((_likeness(a, b) if same_dish(a) != same_dish(b) else 2, a, b) for a in first for b in second), key=lambda x: x[0], reverse=True
    )
    used_first: set[str] = set()
    used_second: set[str] = set()
    found = []
    for alike, a, b in likeness:
        if alike >= ALIKE and a not in used_first and b not in used_second:
            used_first.add(a)
            used_second.add(b)
            found.append((first[a], second[b]))
    return found


def _same_version(one: str, place: int, other: str, other_place: int) -> bool:
    """`place` counts from 1 among the dish's versions, so "(2)" can mean its second size."""
    if not one or not other or one == other:
        return True
    if one.isdigit() != other.isdigit():
        return int(one) == other_place if one.isdigit() else int(other) == place
    if (numbers := re.findall(r"\d+", one)) or re.search(r"\d", other):
        return numbers == re.findall(r"\d+", other)  # "6 pcs" is "6 pieces", but not "12 pcs"
    # "S" is short for "Small".
    return one.startswith(other) or other.startswith(one) or _likeness(one, other) >= ALIKE


def _likeness(one: str, other: str) -> float:
    """From 0 to 1. Spaces are ignored, because "Soya Beancurd" is also written "Soyabean Curd"."""
    return SequenceMatcher(None, one.replace(" ", ""), other.replace(" ", ""), False).ratio()
