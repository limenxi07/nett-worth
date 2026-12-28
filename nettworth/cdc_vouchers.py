"""The CDC voucher rules: whether a place is on the official list, and what the app says (spec 6.8)."""

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from difflib import SequenceMatcher
from enum import StrEnum

from nettworth.review_topics import Vouchers
from nettworth.reviews_plus import a_year_before

FEWEST_PERCENT_ALIKE = 85
FEWEST_PERCENT_IN_SAME_UNIT = 70  # less, because the unit number already points to the place
SHORTEST_INSIDE = 5  # letters and numbers. A shorter name could be inside many others
# Parts of a name that do not say which place it is. The names are in lower case by then.
EXTRAS = (
    r"\(.*?\)",  # "(Maxwell)", "(#01-56)"
    r"\s(@|-|–)\s?.*",  # "@ Maxwell Food Centre", "- Maxwell"
    r"#\w+-\w+",  # a unit number
    r"\b(pte\.?|private) ?(ltd|limited)\b",
    r"[\u3400-\u9fff]+",  # Chinese, because the list has none
)


# The floor, if it is given, and the number, such as 10, K2 or ST10. "#01-NA" has no number. A letter
# after the number, as in "57A", is ignored.
UNIT = re.compile(r"(?:\b(\w?\d+) ?[- ] ?)?\b([a-z]{0,2})(\d+)(?!\d|-[a-z])")


class Answer(StrEnum):
    """In the order they are tried."""

    ON_LIST = "On official list"
    REVIEWS_YES = "Reviews say yes"
    REVIEWS_NO = "Reviews say no"
    NOT_FOUND = "Not found on official list"


@dataclass(frozen=True)
class VoucherAnswer:
    answer: Answer
    reviews: int  # how many say so. 0 if the answer is from the list
    date: str  # of the newest of those reviews, or the day the list was fetched


@dataclass(frozen=True)
class Merchant:
    """One hawker or shop on the official list."""

    name: str
    postal_code: str
    unit_number: str | None


def decide_vouchers(
    is_on_list: bool, checked: str, reviews: Iterable[tuple[str, Vouchers]], today: date
) -> VoucherAnswer:
    """What the app says. `reviews` has the date of each of the place's reviews and what it says."""
    if is_on_list:
        return VoucherAnswer(Answer.ON_LIST, 0, checked)
    oldest = a_year_before(today).isoformat()
    recent = [(day, said) for day, said in reviews if day >= oldest]
    yes = [day for day, said in recent if said is Vouchers.ACCEPTED]
    no = [day for day, said in recent if said is Vouchers.NOT_ACCEPTED]
    if yes and not no:
        return VoucherAnswer(Answer.REVIEWS_YES, len(yes), max(yes))
    if no and not yes:
        return VoucherAnswer(Answer.REVIEWS_NO, len(no), max(no))
    return VoucherAnswer(Answer.NOT_FOUND, 0, checked)


def on_list(
    name: str,
    postal_code: str | None,
    unit_number: str | None,
    hawker_centre: str | None,
    merchants: Iterable[Merchant],
) -> bool:
    """Whether any of these merchants is this place."""
    here = [merchant for merchant in merchants if merchant.postal_code == postal_code]
    return any(_is_same_place(name, unit_number, merchant, hawker_centre) for merchant in here)


def _is_same_place(
    name: str, unit_number: str | None, merchant: Merchant, hawker_centre: str | None
) -> bool:
    """Whether this merchant is the place, if they have the same postal code."""
    same_unit = _same_unit(unit_number, merchant.unit_number)
    if same_unit is False:
        return False
    one, other = _tidy(name, hawker_centre), _tidy(merchant.name, hawker_centre)
    alike = _percent_alike(one, other)
    if same_unit and (alike >= FEWEST_PERCENT_IN_SAME_UNIT or _one_inside_other(one, other)):
        return True
    return alike >= FEWEST_PERCENT_ALIKE or _same(name, merchant.name)


def _same_unit(one: str | None, other: str | None) -> bool | None:
    """Whether the unit numbers agree, or None if either side has none. One place can have several."""
    units, others = _units(one or ""), _units(other or "")
    if not units or not others:
        return None
    return any(
        number == other_number and (not floor or not other_floor or floor == other_floor)
        for floor, number in units
        for other_floor, other_number in others
    )


def _units(written: str) -> list[tuple[str, str]]:
    """[("01", "10"), ("01", "11")] from "#01-10/11". The floor is "" for "Stall 25"."""
    units: list[tuple[str, str]] = []
    floor = ""
    for found in UNIT.finditer(written.lower()):
        floor = found[1] or floor  # "/11" is on the same floor
        units.append((floor, found[2] + found[3].lstrip("0")))
    return units


def _tidy(name: str, hawker_centre: str | None) -> str:
    """ "uncle louis" from "Uncle Louis (Maxwell)". A name with nothing else in it stays whole."""
    whole = unicodedata.normalize("NFKD", name).lower().replace("&", " and ")
    extras = (*EXTRAS, re.escape(hawker_centre.lower())) if hawker_centre else EXTRAS
    return _letters(re.sub("|".join(extras), " ", whole)) or _letters(whole)


def _letters(text: str) -> str:
    """Only letters and numbers, with one space between words."""
    return " ".join(re.sub(r"[^\w\s]", "", re.sub(r"[-_/]", " ", text)).split())


def _same(one: str, other: str) -> bool:
    """Whether the names are the same as written, before `_tidy` takes "(Maxwell)" out of only one."""
    return _letters(one.lower()) == _letters(other.lower())


def _one_inside_other(one: str, other: str) -> bool:
    """Whether "pos muah chee" and "pos muah chee by taunai" share all of the shorter name."""
    shorter, longer = sorted((one.replace(" ", ""), other.replace(" ", "")), key=len)
    return len(shorter) >= SHORTEST_INSIDE and shorter in longer


def _percent_alike(one: str, other: str) -> float:
    """Counts the letters the names share in the same order, out of all the letters in both."""
    return SequenceMatcher(None, one, other, autojunk=False).ratio() * 100
