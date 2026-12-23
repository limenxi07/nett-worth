"""Seam: a whole `make date-night` run."""

from datetime import date, timedelta
from pathlib import Path

from nettworth.date_night import DateNight
from nettworth.date_night_store import DateNightStore
from nettworth.place_type import PlaceType
from nettworth.raw import delete_after_asking, save_reviews
from nettworth.reviews import Review
from nettworth.tag_date_night import TaggedPlace, tag_places


def run(
    folder: Path, *texts: str, kind: PlaceType = PlaceType.RESTAURANT
) -> tuple[DateNight, int] | None:
    """Judge one place with these reviews, newest first, and return what was stored."""
    newest = date(2026, 12, 1)
    reviews = [
        Review(
            f"r{n}", "place-1", (newest - timedelta(days=n)).isoformat(), 4, text, "", None, ()
        )
        for n, text in enumerate(texts)
    ]  # fmt: skip
    if reviews:
        save_reviews(reviews, folder / "raw", "place-1")
    store = DateNightStore(folder / "test.sqlite")
    place = TaggedPlace("place-1", "Test Noodles", kind)
    tag_places([place], store, folder / "raw", date(2026, 12, 24))
    return store.answer("place-1")


def test_reviews_give_the_tag_and_their_text_is_not_stored(tmp_path: Path) -> None:
    found = run(tmp_path, "Romantic SECRETTEXT", "Nice", "Our anniversary")
    assert found == (DateNight.YES, 2)
    assert b"SECRETTEXT" not in (tmp_path / "test.sqlite").read_bytes()


def test_one_review_does_not(tmp_path: Path) -> None:
    assert run(tmp_path, "Romantic", "Nice") == (DateNight.NO, 1)


def test_only_the_newest_60_reviews_count(tmp_path: Path) -> None:
    assert run(tmp_path, "Romantic", *["Nice"] * 59, "Romantic") == (DateNight.NO, 1)


def test_hawker_places_are_not_assessed(tmp_path: Path) -> None:
    found = run(tmp_path, "Romantic", "Romantic", kind=PlaceType.HAWKER)
    assert found == (DateNight.NOT_ASSESSED, 0)


def test_a_place_that_becomes_hawker_loses_its_tag(tmp_path: Path) -> None:
    run(tmp_path, "Romantic", "Romantic")
    found = run(tmp_path, "Romantic", "Romantic", kind=PlaceType.HAWKER)
    assert found == (DateNight.NOT_ASSESSED, 0)


def test_the_tag_outlasts_the_raw_reviews(tmp_path: Path) -> None:
    run(tmp_path, "Romantic", "Date night")
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    assert run(tmp_path) == (DateNight.YES, 2)
