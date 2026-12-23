"""Evaluation sections: does the AI find dishes, and tell whether the reviewer liked them?

There is one for each of two public datasets, where people marked each thing a review sentence
mentions and the opinion of it. Both use the same code and prompt as `make dishes`.

SemEval-2014's licence (MS-NC-NoReD) allows academic, non-commercial use and forbids sharing it.
DimABSA forbids commercial use and has no licence for sharing. So both are kept in `data/`, which
is never committed, and the report quotes neither.
"""

import json
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import batched
from math import ceil
from pathlib import Path
from random import Random

from nettworth.ai import AI, CALLS_AT_ONCE, Ask
from nettworth.dish_reading import read_dishes
from nettworth.dishes import Opinion
from nettworth.eval_section import Result, percent
from nettworth.menus import alike

PASS_MARK = 0.8
MARGIN = 0.1  # the AI must also beat the baseline by this much
SENTENCES_PER_CALL = 40  # about as many as one place has counted reviews
MOST_TUNING_SENTENCES = 400  # enough to improve a prompt with, at 10 calls a run
MOST_FAILURES_SHOWN = 15
ALIKE = 0.85  # how alike two spellings must be, from 0 to 1, to be the same dish

RULES = """\
The score is how often the AI gave the same opinion as the people did, on the dishes it found. \
Dishes it missed are not counted, but the table shows how many it found. \
**This rule was changed after scores on tuning sentences were seen, and before the sentences kept \
aside were read.** At first a missed dish counted as wrong. Most of what the AI missed was not a \
dish: people had marked ingredients such as garlic or crust, which this app should not list. The \
table still shows the score under the first rule.

General words such as "food" or "menu" are not used, and nor are dishes with two different \
opinions, because they have no one right answer.

The baseline uses no AI. It judges the same dishes, by counting praising and complaining words in \
the sentence. "Always positive" shows what guessing would score. \
If that is higher than the baseline, it is the fairer number to compare with."""

SEMEVAL_NOTES = f"""\
The sentences come from SemEval-2014 Task 4, a well-known public dataset of restaurant reviews \
labelled by people. **The AI may have seen this dataset in training**, so its score on new reviews \
could be lower. The reviews are more than ten years old, in English, and about restaurants in the \
United States. They are single sentences, not whole reviews.

{RULES}

The dataset does not say which words are dishes, so a rule chooses them: sentences marked as being \
only about food. Sentences that also discuss service, price or atmosphere are left out, and those \
may be harder.

The dataset's licence allows academic, non-commercial use and forbids sharing it. So sentences \
are given here by their number only."""

PAGES = "http://metashare.ilsp.gr:8080/repository/browse"
GET_SEMEVAL = f"""\
The SemEval-2014 dataset is not on this computer, so this was not tested. Its licence forbids \
sharing it, so it is not in this repository. The AI may have seen this dataset in training, so \
once tested, its score on new reviews could be lower. To get it, make a free META-SHARE account, \
download both of these, and put the two restaurant files in `data/semeval2014/`:

- Training sentences (`Restaurants_Train_v2.xml`): \
{PAGES}/semeval-2014-absa-train-data-v20/683b709298b811e3a0e2842b2b6a04d7c7a19307f18a4940beef6a6143f937f0/
- Test sentences with answers (`Restaurants_Test_Gold.xml`): \
{PAGES}/semeval-2014-absa-test-data-gold-annotations/b98d11cec18211e38229842b2b6a04d77591d40acd7542b7af823a54fb03a155/"""

DIMABSA_NOTES = f"""\
The sentences come from the English restaurant part of DimABSA, made for SemEval-2026 from Yelp \
reviews and labelled by people. It was added because SemEval-2014 is old. Its answers were \
published in February 2026, so the AI is less likely to have seen them in training, but it may \
have seen the reviews. They are single sentences, and none are known to be about Singapore.

{RULES}

The dataset marks which words are about food or drink, so no rule is needed to choose them. Its \
authors forbid commercial use and give no licence for sharing it. So sentences are given here by \
their number only."""

GET_DIMABSA = """\
The DimABSA dataset is not on this computer, so this was not tested. To get it, download \
`eng_restaurant_dev_task3_polarity.jsonl` and `eng_restaurant_test_task3_polarity.jsonl` into \
`data/dimabsa/` from \
https://github.com/DimABSA/DimABSA2026/tree/main/task-dataset/track_a/categorical/subtask_3/eng"""

# Food words that are not a dish. The AI is told to leave these out too.
GENERAL_WORDS = {
    *("food", "foods", "dish", "dishes", "meal", "meals", "menu", "menus", "cuisine", "plate"),
    *("plates", "breakfast", "brunch", "lunch", "dinner", "drink", "drinks", "beverages"),
    *("dessert", "desserts", "appetizer", "appetizers", "starters", "entree", "entrees", "mains"),
    *("main", "course", "courses", "special", "specials", "side", "sides", "portion", "portions"),
    *("ingredient", "ingredients", "selection", "selections", "list", "taste", "flavor"),
    *("flavors", "quality", "variety", "items", "options", "choices", "chef", "kitchen", "eating"),
}
# A term with one of these is not one dish, such as "wine list", "Thai food" or "portion size".
COLLECTION_WORDS = {
    *("list", "menu", "menus", "selection", "selections", "variety", "options"),
    *("food", "foods", "cuisine", "size", "sizes"),
}
DIMABSA_OPINIONS = {"POS": Opinion.POSITIVE, "NEU": Opinion.NEUTRAL, "NEG": Opinion.NEGATIVE}
SMALL_WORDS = {"a", "an", "and", "in", "of", "on", "or", "the", "to", "with"}

# The baseline's words. Chosen before any results were seen, and not adjusted since.
PRAISE_WORDS = {
    *("good", "great", "best", "delicious", "excellent", "amazing", "fresh", "tasty", "perfect"),
    *("love", "loved", "wonderful", "fantastic", "awesome", "yummy", "nice", "recommend"),
    *("favorite", "outstanding", "superb", "tender", "crispy", "flavorful", "incredible", "like"),
}
COMPLAINT_WORDS = {
    *("bad", "worst", "terrible", "awful", "bland", "horrible", "disappointing", "disappointed"),
    *("dry", "cold", "overcooked", "undercooked", "greasy", "oily", "salty", "tasteless", "stale"),
    *("poor", "mediocre", "overpriced", "soggy", "tough", "burnt"),
}
NEGATIONS = {"not", "never", "no", "nothing"}  # and words ending in "n't"


@dataclass(frozen=True)
class KnownSentence:
    number: str  # the dataset's own ID
    text: str
    dishes: tuple[tuple[str, Opinion], ...]  # the right answers


@dataclass(frozen=True)
class Marked:
    """One dish in one sentence, with the opinion the AI gave, or None if it missed the dish."""

    sentence: KnownSentence
    right: Opinion
    given: Opinion | None


def load_semeval(path: Path) -> list[KnownSentence]:
    """The sentences in one SemEval-2014 file that name a dish and hold a clear opinion of it."""
    sentences = []
    for element in ET.parse(path).iter("sentence"):
        dishes = tuple(
            (term.attrib["term"], Opinion(term.attrib["polarity"]))
            for term in element.iter("aspectTerm")
            if term.attrib["polarity"] != "conflict" and _is_dish(term.attrib["term"])
        )
        about = {category.attrib["category"] for category in element.iter("aspectCategory")}
        if dishes and about == {"food"}:
            text = element.findtext("text", "")
            sentences.append(KnownSentence(element.attrib["id"], text, dishes))
    return sentences


def load_dimabsa(path: Path) -> list[KnownSentence]:
    """The sentences in one DimABSA file that name a dish and hold one opinion of it."""
    sentences = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        opinions: dict[str, set[Opinion]] = {}  # a dish can be marked more than once
        for marked in row["Quadruplet"]:
            if marked["Category"].startswith(("FOOD#", "DRINKS#")) and _is_dish(marked["Aspect"]):
                dish = marked["Aspect"].lower()
                opinions.setdefault(dish, set()).add(DIMABSA_OPINIONS[marked["Polarity"]])
        dishes = tuple((dish, held.pop()) for dish, held in opinions.items() if len(held) == 1)
        if dishes:
            sentences.append(KnownSentence(row["ID"], row["Text"], dishes))
    return sentences


class DishSection:
    """Scores the AI on one dataset. Without the dataset, says how to get it."""

    def __init__(
        self,
        title: str,
        notes: str,
        how_to_get: str,
        tuning: Sequence[KnownSentence] = (),
        kept_aside: Sequence[KnownSentence] = (),
    ) -> None:
        self.title, self.notes, self.how_to_get = title, notes, how_to_get
        self.tuning, self.kept_aside = tuning, kept_aside

    def calls(self, final: bool) -> int:
        sets = [self.tuning, self.kept_aside] if final else [self.tuning]
        return sum(ceil(len(sentences) / SENTENCES_PER_CALL) for sentences in sets)

    def run(self, ai: AI, final: bool) -> Result:
        pass_mark = (
            f"{percent(PASS_MARK)} accuracy, and {MARGIN * 100:.0f} points above the baseline"
        )
        if not self.tuning:
            return Result("Not tested: no dataset", pass_mark, False, self.how_to_get)
        tuning, extra = _mark(self.tuning, ai.ask)
        rows = [_row("Tuning", self.tuning, tuning, extra)]
        judged = _found(tuning)
        where = f"{_count(len(judged), 'tuning dish')} found"
        if final:
            kept_aside, extra = _mark(self.kept_aside, ai.ask)
            rows.append(_row("Kept aside", self.kept_aside, kept_aside, extra))
            judged = _found(kept_aside)
            where = f"{_count(len(judged), 'dish')} found, kept aside"
        right, baseline_right = _right(judged), _baseline_right(judged)
        return Result(
            score=f"{_share(right, len(judged))} on {where}",
            pass_mark=pass_mark,
            # Compared as whole numbers of dishes, so exactly 10 points above is a pass.
            passed=bool(judged)
            and right >= round(PASS_MARK * len(judged), 6)
            and right - baseline_right >= round(MARGIN * len(judged), 6),
            details="\n".join(
                [self.notes, "", *_scores(rows), "", *_opinions(tuning), "", *_wrong(tuning)]
            ),
        )


def semeval_section(folder: Path) -> DishSection:
    described = "Dish opinions, SemEval-2014", SEMEVAL_NOTES, GET_SEMEVAL
    tuning, final = folder / "Restaurants_Train_v2.xml", folder / "Restaurants_Test_Gold.xml"
    if not (tuning.exists() and final.exists()):
        return DishSection(*described)
    every = load_semeval(tuning)
    # The seed is fixed, so every run uses the same sentences.
    sample = Random(0).sample(every, min(len(every), MOST_TUNING_SENTENCES))
    return DishSection(*described, sample, load_semeval(final))


def dimabsa_section(folder: Path) -> DishSection:
    described = "Dish opinions, DimABSA", DIMABSA_NOTES, GET_DIMABSA
    # Its training file is not used: those sentences are from an older dataset, not from Yelp.
    tuning, final = (
        folder / f"eng_restaurant_{part}_task3_polarity.jsonl" for part in ("dev", "test")
    )
    if not (tuning.exists() and final.exists()):
        return DishSection(*described)
    return DishSection(*described, load_dimabsa(tuning), load_dimabsa(final))


def _mark(sentences: Sequence[KnownSentence], ask: Ask) -> tuple[list[Marked], int]:
    """Ask about every sentence. Also gives how many names from the AI matched no dish."""
    batches = list(batched(sentences, SENTENCES_PER_CALL))
    with ThreadPoolExecutor(max_workers=CALLS_AT_ONCE) as pool:
        answers = pool.map(lambda batch: read_dishes([s.text for s in batch], ask), batches)
        given = [dishes for batch in answers for dishes in batch]
    marked, extra = [], 0
    for sentence, named in zip(sentences, given, strict=True):
        matches = match_names([term for term, _ in sentence.dishes], list(named))
        extra += len(named) - sum(match is not None for match in matches)
        for (_, right), match in zip(sentence.dishes, matches, strict=True):
            marked.append(Marked(sentence, right, named[match] if match else None))
    return marked, extra


def match_names(terms: Sequence[str], named: Sequence[str]) -> list[str | None]:
    """The name the AI gave for each term, or None. Closest pairs first, and each name once.

    A pair matches if either holds all of the other's words. So "tuna roll" matches "Spicy Tuna
    Rolls", but not "Salmon Roll". Small spelling differences are allowed, because reviewers
    misspell dishes and the AI corrects them: "expresso" matches "Espresso".
    """
    pairs = [
        (len(wanted ^ has), position, name)
        for position, term in enumerate(terms)
        for name in named
        if (wanted := _words(term)) <= (has := _words(name))
        or has <= wanted
        or alike(term, name) >= ALIKE
    ]
    matches: list[str | None] = [None] * len(terms)
    for _, position, name in sorted(pairs):
        if matches[position] is None and name not in matches:
            matches[position] = name
    return matches


def _is_dish(term: str) -> bool:
    return bool(_words(term)) and not COLLECTION_WORDS & set(term.lower().split())


def _words(name: str) -> frozenset[str]:
    """The words that identify a dish, in a form where "Rolls" and "roll" are the same.

    Dropping these endings also joins "berries" to "berry" and "sandwiches" to "sandwich".
    """
    words = (word.strip(".,!?:()\"'").lower() for word in name.replace("-", " ").split())
    return frozenset(
        word.rstrip("eiys") or word
        for word in words
        if word and word not in GENERAL_WORDS | SMALL_WORDS
    )


def baseline(text: str) -> Opinion:
    """Judge a dish by counting opinion words in its sentence, to show what the AI adds."""
    words = [word.strip(".,!?:;()\"'").lower() for word in text.replace("’", "'").split()]
    lead = 0
    for position, word in enumerate(words):
        # "not good" is a complaint, and "not bad" is praise.
        before = words[max(0, position - 3) : position]
        negated = any(w in NEGATIONS or w.endswith("n't") for w in before)
        lead += (word in PRAISE_WORDS) * (-1 if negated else 1)
        lead -= (word in COMPLAINT_WORDS) * (-1 if negated else 1)
    if lead == 0:
        return Opinion.NEUTRAL
    return Opinion.POSITIVE if lead > 0 else Opinion.NEGATIVE


def _found(marked: Sequence[Marked]) -> list[Marked]:
    return [m for m in marked if m.given]


def _share(part: int, whole: int) -> str:
    return percent(part / whole if whole else 0)


def _right(marked: Sequence[Marked]) -> int:
    return sum(m.given is m.right for m in marked)


def _baseline_right(marked: Sequence[Marked]) -> int:
    return sum(baseline(m.sentence.text) is m.right for m in marked)


def _scores(rows: list[str]) -> list[str]:
    return [
        "| Sentences | How many | Dishes | Found by the AI | AI | Baseline | Always positive "
        "| AI, if missed is wrong | Names the AI gave that were not scored |",
        "|---|---|---|---|---|---|---|---|---|",
        *rows,
    ]


def _row(
    name: str, sentences: Sequence[KnownSentence], marked: Sequence[Marked], extra: int
) -> str:
    found = _found(marked)
    scores = [
        _share(len(found), len(marked)),
        _share(_right(found), len(found)),
        _share(_baseline_right(found), len(found)),
        _share(sum(m.right is Opinion.POSITIVE for m in found), len(found)),
        _share(_right(marked), len(marked)),
    ]
    return f"| {name} | {len(sentences)} | {len(marked)} | {' | '.join(scores)} | {extra} |"


def _opinions(marked: Sequence[Marked]) -> list[str]:
    lines = [
        "### By right answer, tuning dishes",
        "",
        "| Right answer | How many | Found by the AI | AI | Baseline |",
        "|---|---|---|---|---|",
    ]
    for opinion in Opinion:
        same = [m for m in marked if m.right is opinion]
        found = _found(same)
        if same:
            lines.append(
                f"| {opinion} | {len(same)} | {_share(len(found), len(same))} "
                f"| {_share(_right(found), len(found))} "
                f"| {_share(_baseline_right(found), len(found))} |"
            )
    return lines


def _wrong(marked: Sequence[Marked]) -> list[str]:
    wrong = [m for m in marked if m.given is not m.right]
    lines = ["### Tuning dishes the AI got wrong or missed", ""]
    if not wrong:
        return [*lines, "None."]
    return [
        *lines,
        f"{len(wrong)} of {len(marked)}. This lists up to {MOST_FAILURES_SHOWN}.",
        "",
        "| Sentence number | Right answer | AI said |",
        "|---|---|---|",
        *(
            f"| {m.sentence.number} | {m.right} | {m.given or 'not found'} |"
            for m in wrong[:MOST_FAILURES_SHOWN]
        ),
    ]


def _count(number: int, name: str) -> str:
    """For example "1 tuning dish" or "4 tuning dishes"."""
    return f"{number} {name}{'' if number == 1 else 'es'}"
