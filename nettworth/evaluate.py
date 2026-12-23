"""`make eval`: test the AI against known answers and write `eval/report.md`.

Each AI task has its own section, in its own file. To add one, write a class with the parts
listed in `eval_section.py` and add it to the list in `main`. No other section needs to change.

There are two kinds of run. `make eval` is the final one: where answers are known, its scores come
from the examples kept aside, which are honest only if nobody improves a prompt to suit them.
`make eval-tuning` leaves those out, so use it while improving a prompt. It writes
`eval/tuning.md`, which is not committed.
"""

import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import yaml

from nettworth.ai import AI, AIError, connect, connect_to_files, latest_version
from nettworth.dish_store import DishStore
from nettworth.eval_dish_agreement import AgreementSection
from nettworth.eval_dishes import dimabsa_section, semeval_section
from nettworth.eval_aircon import AirconSection
from nettworth.eval_aircon import load_places as load_aircon_places
from nettworth.eval_date_night import DateNightSection
from nettworth.eval_date_night import load_places as load_date_night_places
from nettworth.eval_menus import GeneratedMenuSection
from nettworth.eval_menus import load as load_menus
from nettworth.eval_real_menus import PAGE_NOTES, PHOTO_NOTES, RealMenuSection, load_real
from nettworth.eval_reviews import ReviewSection, load
from nettworth.eval_section import Section
from nettworth.menu_reading import PAGE_INSTRUCTIONS, PHOTO_INSTRUCTIONS
from nettworth.raw import RAW
from nettworth.reviews import ReviewStore

ROOT = Path(__file__).parent.parent
VERDICTS = {True: "Pass", False: "Fail", None: "No pass mark"}


def main() -> None:
    models = yaml.safe_load((ROOT / "ai.yaml").read_text())
    examples, menus = ROOT / "eval" / "reviews", ROOT / "eval" / "menus"
    data = ROOT / "data"
    trial = yaml.safe_load((ROOT / "trial_places.yaml").read_text())
    final = "--tuning" not in sys.argv
    report = ROOT / "eval" / ("report.md" if final else "tuning.md")
    try:
        reviewer = latest_version(models["review_model"])
        reader = latest_version(models["menu_model"])
        second = latest_version(models["second_menu_model"])
        ai = AI(connect(reviewer), connect_to_files(reader))
        two_models = {reader: ai.ask_about_file, second: connect_to_files(second)}
        sections: list[Section] = [
            GeneratedMenuSection(load_menus(menus / "generated")),
            RealMenuSection(
                "Reading real menu photos",
                notes=PHOTO_NOTES,
                instructions=PHOTO_INSTRUCTIONS,
                menus=load_real(menus / "real_photos.yaml"),
                folder=RAW / "photos",
                readings=menus / "real_photo_readings.json",
                models=two_models,
            ),
            RealMenuSection(
                "Reading restaurants' websites",
                notes=PAGE_NOTES,
                instructions=PAGE_INSTRUCTIONS,
                menus=load_real(menus / "real_pages.yaml"),
                folder=RAW / "pages",
                readings=menus / "real_page_readings.json",
                models=two_models,
            ),
            ReviewSection(load(examples / "tuning.yaml"), load(examples / "kept_aside.yaml")),
            semeval_section(data / "semeval2014"),
            dimabsa_section(data / "dimabsa"),
            AgreementSection(
                {place["place_id"]: place["name"] for place in trial},
                {
                    reviewer: (ai.ask, DishStore(data / "nettworth.sqlite")),
                    reader: (connect(reader), DishStore(data / "second_dishes.sqlite")),
                },
                ReviewStore(data / "nettworth.sqlite"),
                RAW,
            ),
            AirconSection(
                load_aircon_places(ROOT / "eval" / "aircon" / "places.yaml"),
                RAW / "aircon_test",
                ROOT / "eval" / "aircon" / "readings.json",
                reviewer,
                AI(ai.ask, connect_to_files(reviewer)),
            ),
            DateNightSection(
                load_date_night_places(ROOT / "eval" / "date_night" / "places.yaml"),
                RAW / "date_night_test",
                data / "date_night_test_readings.json",
                reviewer,
                connect_to_files(reviewer),
            ),
        ]
        described = f"{reviewer} for reviews, aircon and date night, {reader} for menus"
        evaluate(sections, ai, described, report, date.today(), final)
    except AIError as error:
        sys.exit(f"{error}\nThe last report was not changed.")


def evaluate(
    sections: Sequence[Section], ai: AI, model: str, report: Path, today: date, final: bool
) -> None:
    """Run every section, then write the report. If one fails, the old report is kept."""
    calls = sum(section.calls(final) for section in sections)
    print(f"{calls} AI calls. No charge: they use the Pro plan's allowance.", flush=True)

    results = [(section.title, section.run(ai, final)) for section in sections]
    summary = [
        f"| {title} | {result.score} | {result.pass_mark} | {VERDICTS[result.passed]} |"
        for title, result in results
    ]
    kind = (
        "This is a final run: where answers are known, scores come from "
        "examples kept aside while prompts were improved."
        if final
        else "This is a tuning run, so it is not the final score. `make eval` gives that, "
        "using examples kept aside."
    )
    lines = [
        "# AI evaluation",
        "",
        f"Model: {model}. Run on {today}. {kind}",
        "",
        "| AI task | Score | Pass mark | Result |",
        "|---|---|---|---|",
        *summary,
    ]
    for title, result in results:
        lines += ["", f"## {title}", "", result.details]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n")
    print("\n".join([*summary, f"Written to {report}"]))


if __name__ == "__main__":
    main()
