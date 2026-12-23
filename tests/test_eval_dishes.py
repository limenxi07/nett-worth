"""Seam 11 again: a whole `make eval` run for dish opinions. Every sentence here is invented."""

import json
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nettworth.ai import AI
from nettworth.dishes import Opinion
from nettworth.eval_dishes import baseline, dimabsa_section, load_semeval, semeval_section
from nettworth.evaluate import evaluate


def sentence(number: int, text: str, terms: Mapping[str, str], category: str = "food") -> str:
    """One sentence as SemEval-2014 writes it."""
    marked = "".join(
        f'<aspectTerm term="{term}" polarity="{polarity}" from="0" to="1"/>'
        for term, polarity in terms.items()
    )
    return (
        f'<sentence id="{number}"><text>{text}</text><aspectTerms>{marked}</aspectTerms>'
        f'<aspectCategories><aspectCategory category="{category}" polarity="positive"/>'
        "</aspectCategories></sentence>"
    )


def dataset(folder: Path, tuning: list[str], final: list[str]) -> Path:
    files = {"Restaurants_Train_v2.xml": tuning, "Restaurants_Test_Gold.xml": final}
    for name, sentences in files.items():
        (folder / name).write_text(f"<sentences>{''.join(sentences)}</sentences>")
    return folder


class FakeAI:
    """Gives set answers: a sentence to the dishes it names. Other sentences have no dish."""

    def __init__(self, answers: Mapping[str, Mapping[str, str]]) -> None:
        self.answers = answers
        self.read: list[str] = []

    def __call__(self, instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        asked = json.loads(text)
        self.read += [item["text"] for item in asked]
        return {
            "reviews": [
                {
                    "number": item["number"],
                    "dishes": [
                        {"name": name, "opinion": opinion}
                        for name, opinion in self.answers.get(item["text"], {}).items()
                    ],
                }
                for item in asked
            ]
        }


def no_files(instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
    raise AssertionError("this section reads no files")


def run(folder: Path, ai: FakeAI, final: bool = False) -> str:
    report = folder / "report.md"
    section = semeval_section(folder)
    evaluate([section], AI(ai, no_files), "small", report, date(2026, 12, 24), final)
    return report.read_text()


def test_scores_the_dishes_the_ai_found_and_shows_how_many_it_missed(tmp_path: Path) -> None:
    dataset(
        tmp_path,
        [
            sentence(1, "Tuna roll was fresh", {"tuna roll": "positive"}),
            sentence(2, "Pad thai was bland", {"pad thai": "negative"}),
            sentence(3, "We had ramen", {"ramen": "neutral"}),
            sentence(4, "Gyoza were great", {"gyoza": "positive"}),
        ],
        [],
    )
    ai = FakeAI(
        {
            "Tuna roll was fresh": {"Tuna Rolls": "positive"},
            "Pad thai was bland": {"Pad Thai": "negative"},
            "We had ramen": {"Ramen": "positive"},
        }
    )
    report = run(tmp_path, ai)
    assert "| Dish opinions, SemEval-2014 | 66.7% on 3 tuning dishes found |" in report
    assert "| Tuning | 4 | 4 | 75% | 66.7% |" in report  # sentences, dishes, found, right


def test_only_dishes_with_a_clear_opinion_are_used(tmp_path: Path) -> None:
    dataset(
        tmp_path,
        [
            sentence(1, "Tuna was fresh", {"tuna": "positive"}),
            sentence(2, "The waiter was rude", {"waiter": "negative"}, category="service"),
            sentence(3, "The food was great", {"food": "positive"}),  # not a dish
            sentence(4, "Good then bad soup", {"soup": "conflict"}),
            sentence(5, "Long wine list", {"wine list": "positive"}),  # many drinks, not one
        ],
        [],
    )
    ai = FakeAI({"Tuna was fresh": {"Tuna": "positive"}})
    assert "| 100% on 1 tuning dish found |" in run(tmp_path, ai)
    assert ai.read == ["Tuna was fresh"]


@pytest.mark.parametrize(("ai_right", "result"), [(8, "Pass"), (7, "Fail")])
def test_passes_at_80_percent(tmp_path: Path, ai_right: int, result: str) -> None:
    texts = [f"Tuna {n}" for n in range(10)]  # no opinion words, so the baseline gets none right
    dataset(tmp_path, [sentence(n, t, {"tuna": "positive"}) for n, t in enumerate(texts)], [])
    ai = FakeAI(
        {t: {"Tuna": "positive" if n < ai_right else "negative"} for n, t in enumerate(texts)}
    )
    assert f"| {ai_right * 10}% on 10 tuning dishes found | 80% accuracy" in run(tmp_path, ai)
    assert f"| {result} |" in run(tmp_path, ai)


@pytest.mark.parametrize(("baseline_right", "result"), [(9, "Pass"), (10, "Fail")])
def test_must_also_beat_the_keyword_baseline_by_10_points(
    tmp_path: Path, baseline_right: int, result: str
) -> None:
    texts = [f"Delicious tuna {n}" if n < baseline_right else f"Tuna {n}" for n in range(10)]
    dataset(tmp_path, [sentence(n, t, {"tuna": "positive"}) for n, t in enumerate(texts)], [])
    ai = FakeAI({text: {"Tuna": "positive"} for text in texts})
    report = run(tmp_path, ai)
    assert f"| {baseline_right * 10}% |" in report
    assert f"| {result} |" in report


def test_the_official_test_set_is_read_only_in_the_final_run(tmp_path: Path) -> None:
    dataset(
        tmp_path,
        [sentence(1, "Tuna was fresh", {"tuna": "positive"})],
        [sentence(2, "Eel was fresh", {"eel": "positive"})],
    )
    ai = FakeAI({"Tuna was fresh": {"Tuna": "positive"}, "Eel was fresh": {"Eel": "positive"}})
    assert "| 100% on 1 tuning dish found |" in run(tmp_path, ai)
    assert ai.read == ["Tuna was fresh"]
    assert "| 100% on 1 dish found, kept aside |" in run(tmp_path, ai, final=True)


def test_the_report_quotes_no_sentence_because_the_licence_forbids_it(tmp_path: Path) -> None:
    dataset(tmp_path, [sentence(77, "Tuna was fresh", {"tuna": "positive"})], [])
    report = run(tmp_path, FakeAI({}))
    assert "| 77 | positive | not found |" in report
    assert "fresh" not in report and "tuna" not in report.lower()


def test_the_report_warns_that_the_ai_may_have_seen_the_dataset(tmp_path: Path) -> None:
    dataset(tmp_path, [sentence(1, "Tuna was fresh", {"tuna": "positive"})], [])
    assert "may have seen this dataset in training" in run(tmp_path, FakeAI({}))


def test_without_the_dataset_it_is_reported_as_not_tested(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ai = FakeAI({})
    report = run(tmp_path, ai)
    assert "| Dish opinions, SemEval-2014 | Not tested: no dataset |" in report
    assert "| Fail |" in report
    assert "metashare.ilsp.gr" in report  # where to get it
    assert "may have seen this dataset in training" in report
    assert ai.read == []
    assert capsys.readouterr().out.startswith("0 AI calls")


def test_a_sentence_with_no_dish_is_left_out(tmp_path: Path) -> None:
    path = dataset(tmp_path, [sentence(1, "Yum", {})], []) / "Restaurants_Train_v2.xml"
    assert load_semeval(path) == []


def test_an_exact_name_is_matched_before_a_longer_one(tmp_path: Path) -> None:
    text = "Great chicken rice, but plain rice was dry"
    dataset(tmp_path, [sentence(1, text, {"rice": "negative"})], [])
    ai = FakeAI({text: {"Chicken Rice": "positive", "Rice": "negative"}})
    assert "| 100% on 1 tuning dish found |" in run(tmp_path, ai)


def test_one_answer_from_the_ai_cannot_score_two_dishes(tmp_path: Path) -> None:
    text = "Tuna roll and salmon roll were great"
    terms = {"tuna roll": "positive", "salmon roll": "positive"}
    dataset(tmp_path, [sentence(1, text, terms)], [])
    assert "| 100% on 1 tuning dish found |" in run(tmp_path, FakeAI({text: {"Roll": "positive"}}))


@pytest.mark.parametrize(
    ("many", "one"),
    [("sandwiches", "Sandwich"), ("berries", "Berry"), ("cookies", "Cookie"), ("eggs", "Egg")],
)
def test_plurals_match(tmp_path: Path, many: str, one: str) -> None:
    dataset(tmp_path, [sentence(1, f"Great {many}", {many: "positive"})], [])
    ai = FakeAI({f"Great {many}": {one: "positive"}})
    assert "| 100% on 1 tuning dish found |" in run(tmp_path, ai)


@pytest.mark.parametrize(
    ("text", "opinion"),
    [
        ("The pizza is good.", Opinion.POSITIVE),
        ("The pizza is not good.", Opinion.NEGATIVE),
        ("The pizza isn't very good.", Opinion.NEGATIVE),
        ("Bland pizza", Opinion.NEGATIVE),
        ("We had pizza", Opinion.NEUTRAL),
    ],
)
def test_the_baseline_counts_opinion_words(text: str, opinion: Opinion) -> None:
    assert baseline(text) is opinion


def yelp(number: int, text: str, *marked: tuple[str, str, str]) -> str:
    """One sentence as DimABSA writes it, from (dish, category, polarity)."""
    quadruplets = [
        {"Aspect": aspect, "Category": category, "Opinion": "x", "Polarity": polarity}
        for aspect, category, polarity in marked
    ]
    return json.dumps({"ID": f"rest26_{number}", "Text": text, "Quadruplet": quadruplets}) + "\n"


def run_dimabsa(folder: Path, ai: FakeAI, *tuning: str, final: tuple[str, ...] = ()) -> str:
    (folder / "eng_restaurant_dev_task3_polarity.jsonl").write_text("".join(tuning))
    (folder / "eng_restaurant_test_task3_polarity.jsonl").write_text("".join(final))
    report = folder / "report.md"
    section = dimabsa_section(folder)
    evaluate([section], AI(ai, no_files), "small", report, date(2026, 12, 24), bool(final))
    return report.read_text()


def test_dimabsa_is_scored_in_the_same_way_on_food_and_drink_only(tmp_path: Path) -> None:
    ai = FakeAI({"Great ale": {"Ale": "positive"}, "Good then bad soup": {"Soup": "neutral"}})
    report = run_dimabsa(
        tmp_path,
        ai,
        yelp(1, "Great ale", ("ale", "DRINKS#QUALITY", "POS")),
        yelp(2, "Dry pie, rude staff", ("pie", "FOOD#QUALITY", "NEG"), ("staff", "SERVICE", "NEG")),
        yelp(3, "Rude staff", ("staff", "SERVICE#GENERAL", "NEG")),
        yelp(4, "Good food", ("food", "FOOD#QUALITY", "POS")),  # not a dish
        yelp(
            5,
            "Good then bad soup",
            ("soup", "FOOD#QUALITY", "POS"),
            ("soup", "FOOD#PRICES", "NEG"),  # two opinions, so there is no one right answer
        ),
    )
    assert "| Dish opinions, DimABSA | 100% on 1 tuning dish found |" in report
    assert ai.read == ["Great ale", "Dry pie, rude staff"]
    assert "| rest26_2 | negative | not found |" in report
    assert "Dry pie" not in report


def test_dimabsa_counts_a_dish_with_two_like_opinions_once(tmp_path: Path) -> None:
    marked = ("ale", "DRINKS#QUALITY", "POS"), ("Ale", "DRINKS#PRICES", "POS")
    ai = FakeAI({"Great cheap ale": {"Ale": "positive"}})
    assert "| 100% on 1 tuning dish found |" in run_dimabsa(
        tmp_path, ai, yelp(1, "Great cheap ale", *marked)
    )


def test_the_dimabsa_test_set_is_read_only_in_the_final_run(tmp_path: Path) -> None:
    ai = FakeAI({"Great ale": {"Ale": "positive"}, "Great eel": {"Eel": "positive"}})
    tuning = yelp(1, "Great ale", ("ale", "DRINKS#QUALITY", "POS"))
    kept = yelp(2, "Great eel", ("eel", "FOOD#QUALITY", "POS"))
    report = run_dimabsa(tmp_path, ai, tuning, final=(kept,))
    assert "| 100% on 1 dish found, kept aside |" in report


@pytest.mark.parametrize(
    ("written", "named", "score"),
    [
        ("expresso", "Espresso", "100%"),
        ("lambchops", "Lamb Chops", "100%"),
        ("chicken satay", "Chicken Salad", None),
    ],
)
def test_a_dish_the_reviewer_misspelt_still_matches(
    tmp_path: Path, written: str, named: str, score: str | None
) -> None:
    dataset(tmp_path, [sentence(1, "It was great", {written: "positive"})], [])
    ai = FakeAI({"It was great": {named: "positive"}})
    report = run(tmp_path, ai)
    assert (f"| {score} on 1 tuning dish found |" in report) == bool(score)


def test_a_whole_cuisine_is_not_a_dish(tmp_path: Path) -> None:
    path = dataset(
        tmp_path,
        [
            sentence(1, "Great Thai food", {"Thai food": "positive"}),
            sentence(2, "Fine French cuisine", {"french cuisine": "positive"}),
            sentence(3, "Big portion sizes", {"portion sizes": "positive"}),
        ],
        [],
    )
    assert load_semeval(path / "Restaurants_Train_v2.xml") == []


def test_finding_no_dish_at_all_is_a_fail(tmp_path: Path) -> None:
    dataset(tmp_path, [sentence(1, "Tuna was fresh", {"tuna": "positive"})], [])
    report = run(tmp_path, FakeAI({}))
    assert "| 0% on 0 tuning dishes found |" in report and "| Fail |" in report


def test_the_report_says_the_pass_rule_was_changed(tmp_path: Path) -> None:
    dataset(tmp_path, [sentence(1, "Tuna was fresh", {"tuna": "positive"})], [])
    assert "changed after scores on tuning sentences were seen" in run(tmp_path, FakeAI({}))
