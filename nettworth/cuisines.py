"""Cuisine: 1 to 3 labels, or none ("Unknown") (spec 6.12).

Any cuisine in the world is allowed. `cuisines.yaml` merges spellings and adds parent labels. A
label it does not have is still used, and returned as new so that a person can check it.
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from string import capwords

import yaml

MOST_LABELS = 3
FEWEST_REVIEWERS = 3  # as for categories. A single review is too often wrong or off topic
RESTAURANT = " restaurant"


@dataclass(frozen=True)
class CuisineRules:
    same_as: Mapping[str, str]  # other spelling, in lower case, to the label to use
    parents: Mapping[str, str]  # regional label to parent, e.g. Teochew to Chinese
    no_parent: frozenset[str]  # checked labels that stand alone
    not_cuisines: frozenset[str]  # words Google uses that are not a cuisine, in lower case
    not_in_names: frozenset[str] = frozenset()  # "greek yogurt" in a name is a food, not a cuisine

    def label(self, written: str) -> str | None:
        """The label to use for this wording, or None if it is not a cuisine."""
        key = written.strip().casefold()
        if not key or key in self.not_cuisines:
            return None
        checked = {label.casefold(): label for label in (*self.no_parent, *self.parents)}
        return self.same_as.get(key) or checked.get(key) or capwords(key)

    def is_new(self, label: str) -> bool:
        return label not in self.no_parent and label not in self.parents

    def with_parent(self, label: str) -> tuple[str, ...]:
        return (label, self.parents[label]) if label in self.parents else (label,)


@dataclass(frozen=True)
class Cuisines:
    labels: tuple[str, ...]  # empty means "Unknown"
    new: tuple[str, ...]  # found but not in cuisines.yaml, even if there was no room for it


def load_cuisine_rules(path: Path) -> CuisineRules:
    data = yaml.safe_load(path.read_text())
    return CuisineRules(
        same_as={written.casefold(): label for written, label in data["same_as"].items()},
        parents=data["parents"],
        no_parent=frozenset(data["no_parent"]),
        not_cuisines=frozenset(word.casefold() for word in data["not_cuisines"]),
        not_in_names=frozenset(words.casefold() for words in data["not_in_names"]),
    )


def find_cuisines(
    google_categories: Sequence[str],
    reviews: Iterable[Iterable[str]],
    rules: CuisineRules,
    name: str = "",
    menu: Iterable[str] = (),
) -> Cuisines:
    """Google's categories first, then the place's name, its menu and what reviewers say most.

    `menu` is the cuisines the AI found in the dish names. Each review is its cuisines.
    """
    found = [
        *_from_google(google_categories, rules),
        *_from_name(name, rules),
        *(label for written in menu if (label := rules.label(written))),
        *_from_reviews(reviews, rules),
    ]
    chosen: list[str] = []
    for label in found:
        # A regional label goes in with its parent or not at all, so both filters find the place.
        added = [name for name in rules.with_parent(label) if name not in chosen]
        if len(chosen) + len(added) <= MOST_LABELS:
            chosen += added
    new = dict.fromkeys(label for label in found if rules.is_new(label))
    return Cuisines(tuple(chosen), tuple(new))


def _from_google(categories: Sequence[str], rules: CuisineRules) -> list[str]:
    """ "Italian restaurant" names a cuisine. "Restaurant" and "Italian grocery store" do not."""
    named = [
        rules.label(category[: -len(RESTAURANT)])
        for category in categories
        if category.lower().endswith(RESTAURANT)
    ]
    return [label for label in named if label]


def _from_name(name: str, rules: CuisineRules) -> list[str]:
    """Words of cuisines.yaml in the name, such as "Ah Ter Teochew Fishball Noodles"."""
    text = name.casefold()
    for words in rules.not_in_names:
        text = text.replace(words, " ")
    known = {*rules.same_as, *(label.casefold() for label in (*rules.no_parent, *rules.parents))}
    # Longest first, so "South Indian" is not read as "Indian".
    any_of = "|".join(re.escape(words) for words in sorted(known, key=len, reverse=True))
    named = [rules.label(words) for words in re.findall(rf"\b(?:{any_of})\b", text)]
    return [label for label in named if label]


def _from_reviews(reviews: Iterable[Iterable[str]], rules: CuisineRules) -> list[str]:
    """What enough reviewers name, most mentioned first."""
    reviewers: Counter[str] = Counter()
    for cuisines in reviews:
        labels = [label for written in cuisines if (label := rules.label(written))]
        # A set, so that saying both "Teochew" and "Chinese" counts once for Chinese.
        reviewers.update({name for label in labels for name in rules.with_parent(label)})
    ranked = sorted(reviewers.items(), key=lambda one: (-one[1], one[0]))
    return [label for label, count in ranked if count >= FEWEST_REVIEWERS]
