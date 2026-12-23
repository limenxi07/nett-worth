"""Evaluation section: does the AI find dishes, and tell whether the reviewer liked them?

It reads restaurant review sentences from SemEval-2014 Task 4, where people marked each thing
mentioned and the opinion of it. It uses the same code and prompt as `make dishes`.

The dataset's licence (MS-NC-NoReD) allows academic, non-commercial use and forbids sharing it.
So it is kept in `data/`, which is never committed, and the report quotes none of it.
"""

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

PASS_MARK = 0.8
MARGIN = 0.1  # the AI must also beat the baseline by this much
SENTENCES_PER_CALL = 40  # about as many as one place has counted reviews
MOST_TUNING_SENTENCES = 400  # enough to improve a prompt with, at 10 calls a run
MOST_FAILURES_SHOWN = 15

TUNING_FILE = "Restaurants_Train*.xml"
FINAL_FILE = "Restaurants*Gold.xml"
PAGES = "http://metashare.ilsp.gr:8080/repository/browse"

HOW_TO_GET_IT = f"""\
The SemEval-2014 dataset is not on this computer, so this was not tested. Its licence forbids \
sharing it, so it is not in this repository. The AI may have seen this dataset in training, so \
once tested, its score on new reviews could be lower. To get it, make a free META-SHARE account, download \
both of these, and put the two restaurant files in `data/semeval2014/`:

- Training sentences (`Restaurants_Train_v2.xml`): \
{PAGES}/semeval-2014-absa-train-data-v20/683b709298b811e3a0e2842b2b6a04d7c7a19307f18a4940beef6a6143f937f0/
- Test sentences with answers (a name ending in `Gold.xml`): \
{PAGES}/semeval-2014-absa-test-data-gold-annotations/b98d11cec18211e38229842b2b6a04d77591d40acd7542b7af823a54fb03a155/"""

NOTES = """\
The sentences come from SemEval-2014 Task 4, a public dataset of restaurant reviews labelled by \
people. **The AI may have seen this dataset in training**, so its score on new reviews could be \
lower. They are single sentences in English about restaurants in the United States, not whole \
reviews of places in Singapore.

A dish is right only if the AI found it and gave the same opinion as the people did. A dish it \
missed counts as wrong. The dataset does not say which words are dishes, so a rule chooses them: \
sentences marked as being only about food, without general words such as "food" or "menu". Dishes \
with a conflicting opinion are left out, as is usual with this dataset. Sentences that also \
discuss service, price or atmosphere are left out too, and those may be harder.

The baseline uses no AI. It is told which dishes to judge, so it cannot miss one, and it counts \
praising and complaining words in the sentence. "Always positive" shows what guessing would score. \
If that is higher than the baseline, it is the fairer number to compare with.

The dataset's licence allows academic, non-commercial use and forbids sharing it. So sentences \
are given here by their number only."""

# Food words that are not a dish. The AI is told to leave these out too.
GENERAL_WORDS = {
    *("food", "foods", "dish", "dishes", "meal", "meals", "menu", "menus", "cuisine", "plate"),
    *("plates", "breakfast", "brunch", "lunch", "dinner", "drink", "drinks", "beverages"),
    *("dessert", "desserts", "appetizer", "appetizers", "starters", "entree", "entrees", "mains"),
    *("main", "course", "courses", "special", "specials", "side", "sides", "portion", "portions"),
    *("ingredient", "ingredients", "selection", "selections", "list", "taste", "flavor"),
    *("flavors", "quality", "variety", "items", "options", "choices", "chef", "kitchen", "eating"),
}
# A term with one of these is many dishes, such as "wine list" or "sushi menu".
COLLECTION_WORDS = {"list", "menu", "menus", "selection", "selections", "variety", "options"}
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


class DishSection:
    title = "Dish opinions"

    def __init__(self, folder: Path) -> None:
        tuning, final = (sorted(folder.glob(name)) for name in (TUNING_FILE, FINAL_FILE))
        self.found = bool(tuning and final)
        if self.found:
            every = load_semeval(tuning[0])
            # The seed is fixed, so every run uses the same sentences.
            self.tuning = Random(0).sample(every, min(len(every), MOST_TUNING_SENTENCES))
            self.kept_aside = load_semeval(final[0])

    def calls(self, final: bool) -> int:
        if not self.found:
            return 0
        sets = [self.tuning, self.kept_aside] if final else [self.tuning]
        return sum(ceil(len(sentences) / SENTENCES_PER_CALL) for sentences in sets)

    def run(self, ai: AI, final: bool) -> Result:
        pass_mark = (
            f"{percent(PASS_MARK)} accuracy, and {MARGIN * 100:.0f} points above the baseline"
        )
        if not self.found:
            return Result("Not tested: no dataset", pass_mark, False, HOW_TO_GET_IT)
        tuning, extra = _mark(self.tuning, ai.ask)
        rows = [_row("Tuning", self.tuning, tuning, extra)]
        judged, where = tuning, _count(len(tuning), "tuning dish")
        if final:
            judged, extra = _mark(self.kept_aside, ai.ask)
            rows.append(_row("Kept aside", self.kept_aside, judged, extra))
            where = f"{_count(len(judged), 'dish')} kept aside"
        right, baseline_right = _right(judged), _baseline_right(judged)
        return Result(
            score=f"{percent(right / len(judged))} on {where}",
            pass_mark=pass_mark,
            # Compared as whole numbers of dishes, so exactly 10 points above is a pass.
            passed=right >= round(PASS_MARK * len(judged), 6)
            and right - baseline_right >= round(MARGIN * len(judged), 6),
            details="\n".join(
                [NOTES, "", *_scores(rows), "", *_opinions(tuning), "", *_wrong(tuning)]
            ),
        )


def _mark(sentences: Sequence[KnownSentence], ask: Ask) -> tuple[list[Marked], int]:
    """Ask about every sentence. Also gives how many names from the AI matched no dish."""
    batches = list(batched(sentences, SENTENCES_PER_CALL))
    with ThreadPoolExecutor(max_workers=CALLS_AT_ONCE) as pool:
        answers = pool.map(lambda batch: read_dishes([s.text for s in batch], ask), batches)
        given = [dishes for batch in answers for dishes in batch]
    marked, extra = [], 0
    for sentence, named in zip(sentences, given, strict=True):
        matches = _match([term for term, _ in sentence.dishes], list(named))
        extra += len(named) - sum(match is not None for match in matches)
        for (_, right), match in zip(sentence.dishes, matches, strict=True):
            marked.append(Marked(sentence, right, named[match] if match else None))
    return marked, extra


def _match(terms: Sequence[str], named: Sequence[str]) -> list[str | None]:
    """The name the AI gave for each term, or None. Closest pairs first, and each name once.

    A pair matches if either holds all of the other's words. So "tuna roll" matches "Spicy Tuna
    Rolls", but not "Salmon Roll".
    """
    pairs = [
        (len(wanted ^ has), position, name)
        for position, term in enumerate(terms)
        for name in named
        if (wanted := _words(term)) <= (has := _words(name)) or has <= wanted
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
        word.rstrip("eiys") or word for word in words if word and word not in GENERAL_WORDS | SMALL_WORDS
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


def _right(marked: Sequence[Marked]) -> int:
    return sum(m.given is m.right for m in marked)


def _baseline_right(marked: Sequence[Marked]) -> int:
    return sum(baseline(m.sentence.text) is m.right for m in marked)


def _scores(rows: list[str]) -> list[str]:
    return [
        "| Sentences | How many | Dishes | AI | AI, on dishes it found | Baseline "
        "| Always positive | Names the AI gave that were not scored |",
        "|---|---|---|---|---|---|---|---|",
        *rows,
    ]


def _row(
    name: str, sentences: Sequence[KnownSentence], marked: Sequence[Marked], extra: int
) -> str:
    found = [m for m in marked if m.given]
    positive = sum(m.right is Opinion.POSITIVE for m in marked)
    shares = [
        _right(marked) / len(marked),
        _right(found) / len(found) if found else 0,
        _baseline_right(marked) / len(marked),
        positive / len(marked),
    ]
    scores = " | ".join(percent(share) for share in shares)
    return f"| {name} | {len(sentences)} | {len(marked)} | {scores} | {extra} |"


def _opinions(marked: Sequence[Marked]) -> list[str]:
    lines = [
        "### By right answer, tuning dishes",
        "",
        "| Right answer | How many | AI | AI missed the dish | Baseline |",
        "|---|---|---|---|---|",
    ]
    for opinion in Opinion:
        same = [m for m in marked if m.right is opinion]
        if same:
            missed = sum(m.given is None for m in same)
            lines.append(
                f"| {opinion} | {len(same)} | {percent(_right(same) / len(same))} "
                f"| {missed} | {percent(_baseline_right(same) / len(same))} |"
            )
    return lines


def _wrong(marked: Sequence[Marked]) -> list[str]:
    wrong = [m for m in marked if m.given is not m.right]
    lines = ["### Tuning dishes the AI got wrong", ""]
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
