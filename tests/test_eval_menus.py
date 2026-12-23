"""Seam 11 again: a whole `make eval` run for the two menu sections, with the AIs faked."""

from collections import Counter
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from nettworth.ai import AI
from nettworth.eval_menus import GeneratedMenuSection, KnownMenu, load
from nettworth.eval_real_menus import RealMenu, RealMenuSection, load_real
from nettworth.eval_section import Section
from nettworth.evaluate import ROOT, evaluate
from nettworth.menus import Stated

TODAY = date(2026, 12, 24)
Prices = Mapping[str, str]


class FakeReader:
    """Reads each photo as the dishes and prices given for its file name."""

    def __init__(self, seen: Mapping[str, Prices], charges: str = "nothing") -> None:
        self.seen, self.charges = seen, charges
        self.read: list[str] = []

    def __call__(self, instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        self.read.append(file.stem)
        items = [
            {"name": name, "type": "Main", "kinds": [], "price": float(price)}
            for name, price in self.seen[file.stem].items()
        ]
        return {
            "items": items,
            "charges": self.charges,
            "service_charge_percent": None,
            "promotion": False,
        }


def no_text(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
    raise AssertionError("the menu sections only read files")


def known(name: str, prices: Prices, distortion: str = "", kept_aside: bool = False) -> KnownMenu:
    items = tuple((dish, Decimal(price)) for dish, price in prices.items())
    return KnownMenu(Path(f"{name}.jpg"), distortion, kept_aside, Stated.NOTHING, items, items[:1])


def run(folder: Path, reader: FakeReader, section: Section, final: bool = False) -> str:
    report = folder / "report.md"
    evaluate([section], AI(no_text, reader), "small", report, TODAY, final)
    return report.read_text()


LAKSA = {"Laksa": "6.00", "Satay": "0.80"}


def test_scores_clean_and_distorted_images_against_their_own_pass_marks(tmp_path: Path) -> None:
    menus = [known("a", LAKSA), known("b", LAKSA, "blur")]
    report = run(tmp_path, FakeReader({"a": LAKSA, "b": LAKSA}), GeneratedMenuSection(menus))
    assert (
        "| 100% of 2 prices on clean images, 100% of 2 on distorted ones, from tuning images "
        "| 95% clean, 85% distorted | Pass |" in report
    )


def test_fails_if_either_kind_is_under_its_mark(tmp_path: Path) -> None:
    menus = [known("a", LAKSA), known("b", LAKSA, "tilt")]
    wrong = {"Laksa": "6.00", "Satay": "0.90"}
    for seen in ({"a": wrong, "b": LAKSA}, {"a": LAKSA, "b": wrong}):
        assert "| Fail |" in run(tmp_path, FakeReader(seen), GeneratedMenuSection(menus))


def test_missed_and_invented_dishes_both_count_against_the_score(tmp_path: Path) -> None:
    menus = [known("a", LAKSA), known("b", LAKSA, "glare")]
    reader = FakeReader({"a": {"Laksa": "6.00"}, "b": {**LAKSA, "Beer": "9", "Wine": "12"}})
    report = run(tmp_path, reader, GeneratedMenuSection(menus))
    assert "50% of 2 prices on clean images, 50% of 4 on distorted ones" in report
    assert "| b | glare | not on the menu | Beer $9.00 |" in report
    assert "| a | clean | Satay $0.80 | missed |" in report


def test_a_dish_is_matched_by_name_so_swapped_prices_are_wrong(tmp_path: Path) -> None:
    menus = [known("a", LAKSA), known("b", LAKSA, "tilt")]
    reader = FakeReader({"a": {"Satay": "0.80", "Laksa": "6"}, "b": {"Laksa": "0.8", "Satay": "6"}})
    report = run(tmp_path, reader, GeneratedMenuSection(menus))
    assert "100% of 2 prices on clean images, 0% of 2 on distorted ones" in report


def test_a_small_spelling_or_size_difference_is_still_the_same_dish(tmp_path: Path) -> None:
    sizes = {"Rojak (Small)": "5", "Rojak (Medium)": "8", "Rojak (Large)": "10"}
    menus = [known("a", sizes), known("b", {"Soya Beancurd": "2"}, "blur")]
    reader = FakeReader(
        {"a": {"Rojak (1)": "5", "Rojak (2)": "8", "Rojak (3)": "10"}, "b": {"Soyabean Curd": "2"}}
    )
    report = run(tmp_path, reader, GeneratedMenuSection(menus))
    assert "100% of 3 prices on clean images, 100% of 1 on distorted ones" in report


def test_menus_kept_aside_are_read_only_in_the_final_run_and_never_shown(tmp_path: Path) -> None:
    menus = [
        *(known("a", LAKSA), known("b", LAKSA, "blur")),
        *(known("c", {"Secret": "3"}, kept_aside=True), known("d", LAKSA, "tilt", True)),
    ]
    section = GeneratedMenuSection(menus)
    seen: dict[str, Prices] = {"a": LAKSA, "b": LAKSA, "c": {"Secret": "4"}, "d": LAKSA}
    tuning, final = FakeReader(seen), FakeReader(seen)
    run(tmp_path, tuning, section)
    assert sorted(tuning.read) == ["a", "b"] and section.calls(final=False) == 2

    report = run(tmp_path, final, section, final=True)
    assert sorted(final.read) == ["a", "b", "c", "d"] and section.calls(final=True) == 4
    assert "0% of 1 prices on clean images, 100% of 2 on distorted ones, kept aside" in report
    assert "Secret" not in report


def test_report_has_the_baseline_and_says_generated_menus_are_easier(tmp_path: Path) -> None:
    menus = [known("a", LAKSA), known("b", LAKSA, "blur")]
    report = run(tmp_path, FakeReader({"a": LAKSA, "b": LAKSA}), GeneratedMenuSection(menus))
    assert "| Tuning, clean | 1 | 2 | 100% | 50% |" in report
    assert "easier than real photos" in report


def real(
    folder: Path, first: FakeReader, second: FakeReader, photos: Mapping[str, str]
) -> RealMenuSection:
    raw = folder / "photos"
    raw.mkdir(exist_ok=True)
    for photo in first.seen:
        (raw / f"{photo}.jpg").write_bytes(b"JPEG")
    chosen = [RealMenu(f"{photo}.jpg", place) for photo, place in photos.items()]
    models = {"small": first, "other": second}
    return RealMenuSection("Real", "", "PROMPT", chosen, raw, folder / "readings.json", models)


def test_real_photos_score_how_often_two_models_agree(tmp_path: Path) -> None:
    first = FakeReader({"p1": LAKSA, "p2": {"Beer": "16", "Wine": "12"}})
    second = FakeReader({"p1": LAKSA, "p2": {"Beer": "18", "Wine": "12"}})
    report = run(tmp_path, first, real(tmp_path, first, second, {"p1": "Stall", "p2": "Bar"}))
    assert "| 75% agreement on 4 prices in 2 files | 90% agreement | Fail |" in report
    assert "| Bar | p2.jpg | Beer $16.00 | Beer $18.00 |" in report


def test_a_dish_only_one_model_read_is_a_disagreement(tmp_path: Path) -> None:
    first, second = FakeReader({"p1": LAKSA}), FakeReader({"p1": {"Laksa": "6"}})
    report = run(tmp_path, first, real(tmp_path, first, second, {"p1": "Stall"}))
    assert "| 50% agreement on 2 prices in 1 file |" in report
    assert "| Stall | p1.jpg | Satay $0.80 | not read |" in report
    assert "Of the dishes both models named alike, 100% have the same price." in report


def test_two_models_wording_one_dish_differently_still_agree(tmp_path: Path) -> None:
    first = FakeReader({"p1": {"Classic Tarte": "20", "Snails": "24", "Laksa": "6", "Tea": "1"}})
    second = FakeReader({"p1": {"Alsatian Special": "20", "Escargot": "24", "Laksa": "7"}})
    report = run(tmp_path, first, real(tmp_path, first, second, {"p1": "Stall"}))
    assert "| 50% agreement on 4 prices in 1 file |" in report
    assert "| Stall | p1.jpg | Laksa $6.00 | Laksa $7.00 |" in report
    assert "| Stall | p1.jpg | Tea $1.00 | not read |" in report
    assert "Tarte" not in report
    assert "This rule was changed on 24 December 2026, after the scores had been seen" in report


def test_each_price_is_paired_only_once(tmp_path: Path) -> None:
    first = FakeReader({"p1": {"Mocha": "5", "Latte": "5"}})
    second = FakeReader({"p1": {"Iced Tea": "5"}})
    report = run(tmp_path, first, real(tmp_path, first, second, {"p1": "Stall"}))
    assert "| 50% agreement on 2 prices in 1 file |" in report


def test_two_models_agreeing_is_never_called_accuracy(tmp_path: Path) -> None:
    first, second = FakeReader({"p1": LAKSA}), FakeReader({"p1": LAKSA})
    report = run(tmp_path, first, real(tmp_path, first, second, {"p1": "Stall"}))
    assert "| 100% agreement on 2 prices in 1 file | 90% agreement | Pass |" in report
    assert "accura" not in report.lower()
    assert "both can be wrong in the same way" in report


def test_readings_are_kept_so_the_photos_can_be_deleted(tmp_path: Path) -> None:
    first, second = FakeReader({"p1": LAKSA}), FakeReader({"p1": LAKSA})
    section = real(tmp_path, first, second, {"p1": "Stall"})
    assert section.calls(final=True) == 2
    before = run(tmp_path, first, section)
    assert section.calls(final=True) == 0

    (tmp_path / "photos" / "p1.jpg").unlink()
    assert run(tmp_path, first, section) == before
    assert first.read == second.read == ["p1"]


def test_a_changed_prompt_reads_photos_again_unless_they_are_gone(tmp_path: Path) -> None:
    first, second = FakeReader({"p1": LAKSA}), FakeReader({"p1": LAKSA})
    section = real(tmp_path, first, second, {"p1": "Stall"})
    run(tmp_path, first, section)
    readings = tmp_path / "readings.json"
    readings.write_text(readings.read_text().replace('"made_from": "', '"made_from": "old'))
    assert section.calls(final=False) == 2

    (tmp_path / "photos" / "p1.jpg").unlink()
    assert section.calls(final=False) == 0
    assert "read with an earlier version of the instructions" in run(tmp_path, first, section)


def test_the_committed_set_is_100_menus_with_20_kept_aside() -> None:
    menus = load(ROOT / "eval" / "menus" / "generated")
    assert len(menus) == 100 and all(menu.image.exists() for menu in menus)
    kinds = Counter((menu.kept_aside, bool(menu.distortion)) for menu in menus)
    assert kinds == {(False, False): 40, (False, True): 40, (True, False): 10, (True, True): 10}
    faults = {menu.distortion for menu in menus if menu.kept_aside}
    assert faults == {"", "blur", "tilt", "glare", "unusual font"}


def test_30_real_photos_are_chosen_and_none_is_committed() -> None:
    chosen = load_real(ROOT / "eval" / "menus" / "real_photos.yaml")
    assert len({menu.file for menu in chosen}) == 30
    committed = {path.stem for path in (ROOT / "eval").rglob("*.jpg")}
    assert committed == {f"{number:03}" for number in range(1, 101)}


def test_agreement_is_also_shown_for_each_place(tmp_path: Path) -> None:
    first = FakeReader({"p1": LAKSA, "p2": {"Beer": "16"}})
    second = FakeReader({"p1": LAKSA, "p2": {"Beer": "18"}})
    report = run(tmp_path, first, real(tmp_path, first, second, {"p1": "Stall", "p2": "Bar"}))
    assert "| Stall | 2 | 100% |" in report and "| Bar | 1 | 0% |" in report
