"""Seam: a place's Google categories and what its reviews say in, its cuisines out (spec 6.12)."""

from pathlib import Path

import pytest

from nettworth.cuisines import CuisineRules, find_cuisines, load_cuisine_rules

RULES = CuisineRules(
    same_as={"switzerland": "Swiss", "izakaya": "Japanese"},
    parents={"Teochew": "Chinese", "Hainanese": "Chinese", "Sicilian": "Italian"},
    no_parent=frozenset({"Swiss", "Japanese", "Chinese", "Italian", "French", "Western"}),
    not_cuisines=frozenset({"brunch"}),
)
NO_REVIEWS: list[tuple[str, ...]] = []


def test_google_categories_name_the_cuisine() -> None:
    found = find_cuisines(["Japanese restaurant", "Bar", "Restaurant"], NO_REVIEWS, RULES)
    assert found.labels == ("Japanese",)
    assert found.new == ()


def test_words_that_are_not_cuisines_are_ignored() -> None:
    found = find_cuisines(["Brunch restaurant"], NO_REVIEWS, RULES)
    assert (found.labels, found.new) == ((), ())


def test_spellings_are_merged() -> None:
    assert find_cuisines(["Izakaya restaurant"], NO_REVIEWS, RULES).labels == ("Japanese",)
    assert find_cuisines([], [("Switzerland",), ("swiss",), ("Swiss",)], RULES).labels == ("Swiss",)


def test_a_regional_label_also_gets_its_parent() -> None:
    labels = find_cuisines(["Teochew restaurant"], NO_REVIEWS, RULES).labels
    assert labels == ("Teochew", "Chinese")


def test_a_cuisine_from_reviews_needs_three_reviewers() -> None:
    assert find_cuisines([], [("French",)] * 2, RULES).labels == ()
    assert find_cuisines([], [("French",)] * 3, RULES).labels == ("French",)


def test_a_reviewer_who_names_a_regional_cuisine_also_counts_for_its_parent() -> None:
    reviews = [("Teochew",), ("Hainanese", "Chinese"), ("Chinese",)]
    assert find_cuisines([], reviews, RULES).labels == ("Chinese",)


def test_a_new_label_is_accepted_and_listed_for_checking() -> None:
    found = find_cuisines(["Georgian restaurant"], [("Basque",)] * 3, RULES)
    assert found.labels == ("Georgian", "Basque")
    assert found.new == ("Georgian", "Basque")


def test_capital_letters_do_not_split_a_new_label() -> None:
    found = find_cuisines([], [("Basque",), ("basque",), ("BASQUE",)], RULES)
    assert (found.labels, found.new) == (("Basque",), ("Basque",))


def test_a_new_label_is_listed_even_if_there_was_no_room_for_it() -> None:
    google = ["Western restaurant", "Japanese restaurant", "Swiss restaurant", "Basque restaurant"]
    found = find_cuisines(google, NO_REVIEWS, RULES)
    assert found.labels == ("Western", "Japanese", "Swiss")
    assert found.new == ("Basque",)


def test_a_new_label_too_few_reviewers_gave_is_not_listed() -> None:
    assert find_cuisines([], [("Basque",)], RULES).new == ()


def test_at_most_three_with_google_first_and_then_the_most_mentioned() -> None:
    reviews = [("French", "Swiss")] * 3 + [("French",)]
    labels = find_cuisines(["Western restaurant", "Japanese restaurant"], reviews, RULES).labels
    assert labels == ("Western", "Japanese", "French")


def test_a_regional_label_is_left_out_if_its_parent_does_not_fit() -> None:
    google = ["Western restaurant", "Japanese restaurant", "Sicilian restaurant"]
    assert find_cuisines(google, NO_REVIEWS, RULES).labels == ("Western", "Japanese")


def test_the_real_file_adds_chinese_to_teochew() -> None:
    rules = load_cuisine_rules(Path(__file__).parent.parent / "cuisines.yaml")
    assert find_cuisines(["Teochew restaurant"], NO_REVIEWS, rules).labels == ("Teochew", "Chinese")
    assert find_cuisines([], [("Switzerland",)] * 3, rules).labels == ("Swiss",)


@pytest.mark.parametrize("name", ["same_as", "parents"])
def test_the_real_file_only_points_to_checked_labels(name: str) -> None:
    rules = load_cuisine_rules(Path(__file__).parent.parent / "cuisines.yaml")
    targets: dict[str, str] = getattr(rules, name)
    assert set(targets.values()) <= rules.no_parent | set(rules.parents)


def test_a_cuisine_in_the_name_comes_after_google_and_before_the_menu() -> None:
    name = "Ah Ter Teochew Fishball Noodles"
    assert find_cuisines([], NO_REVIEWS, RULES, name).labels == ("Teochew", "Chinese")
    found = find_cuisines(["Thai restaurant"], NO_REVIEWS, RULES, "Swiss Corner", ["French"])
    assert found.labels == ("Thai", "Swiss", "French")


def test_part_of_a_word_or_a_food_in_the_name_is_not_a_cuisine() -> None:
    rules = load_cuisine_rules(Path(__file__).parent.parent / "cuisines.yaml")
    for name in ("Thailicious", "The Specialty Greek Yogurt Cafe", "Phoenix"):
        assert find_cuisines([], NO_REVIEWS, rules, name).labels == ()
    assert find_cuisines([], NO_REVIEWS, rules, "Best South Indian").labels == (
        "South Indian", "Indian",
    )  # fmt: skip


def test_the_menu_comes_before_reviews_and_uses_the_same_spellings() -> None:
    found = find_cuisines([], [("French",)] * 3, RULES, menu=["Switzerland"])
    assert found.labels == ("Swiss", "French")
    assert find_cuisines([], NO_REVIEWS, RULES, menu=["Basque"]).new == ("Basque",)
