"""Seam 5: a whole `make reviews` run, with Apify replaced by invented reviews."""

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from nettworth.collect_reviews import OverBudget, collect_reviews
from nettworth.raw import delete_after_asking
from nettworth.reviews import Fetched, Photo, Review, ReviewStore

PLACES = {"place-1": "Test Noodles", "place-2": "Empty Cafe"}


def review(review_id: str = "r1", photos: int = 0, **changes: object) -> Review:
    base = Review(
        review_id=review_id,
        place_id="place-1",
        date="2026-12-20",
        stars=2,
        text="REVIEW-TEXT",
        translation="REVIEW-TRANSLATION",
        language="zh",
        photos=photos_dated("2026-12-19", photos, review_id),
    )
    return replace(base, **changes)  # type: ignore[arg-type]


def photos_dated(date: str, count: int, name: str) -> tuple[Photo, ...]:
    link = "https://example.com/PHOTO-LINK"
    return tuple(Photo(f"{name}-p{n}", date, f"{link}/{n}") for n in range(count))


class FakeApify:
    def __init__(self, *reviews: Review, spent: float = 0) -> None:
        self.reviews, self.spent = list(reviews), spent
        self.caps: list[float] = []

    def spent_this_month_usd(self) -> float:
        return self.spent

    def newest_reviews(self, place_ids: Sequence[str], per_place: int, max_usd: float) -> Fetched:
        self.caps.append(max_usd)
        return Fetched(self.reviews, cost_usd=0.01)


def run(
    folder: Path,
    apify: FakeApify,
    limit: float = 5,
    gone: str = "none",
    today: date = date(2026, 12, 23),
) -> ReviewStore:
    store = ReviewStore(folder / "test.sqlite")
    collect_reviews(
        PLACES,
        apify,
        lambda link: None if gone in link else b"PHOTO",
        store,
        folder / "raw",
        limit,
        today,
    )
    return store


def test_stores_one_record_per_review(tmp_path: Path) -> None:
    store = run(tmp_path, FakeApify(review("r1"), review("r2", stars=5, text="")))
    assert store.reviews("place-1") == [
        ("r1", "2026-12-20", 2, True),
        ("r2", "2026-12-20", 5, False),
    ]


def test_running_again_does_not_duplicate_and_picks_up_edits(tmp_path: Path) -> None:
    run(tmp_path, FakeApify(review("r1", photos=1)))
    store = run(tmp_path, FakeApify(review("r1", photos=1, stars=4, date="2026-12-22")))
    assert store.reviews("place-1") == [("r1", "2026-12-22", 4, True)]
    assert store.photos("place-1") == [("r1-p0", "2026-12-19")]


def test_text_and_photos_stay_in_the_raw_folder_only(tmp_path: Path) -> None:
    run(tmp_path, FakeApify(review(photos=1)))
    database = (tmp_path / "test.sqlite").read_bytes()
    assert b"r1-p0" in database
    for private in (b"REVIEW-TEXT", b"REVIEW-TRANSLATION", b"PHOTO-LINK", b"PHOTO"):
        assert private not in database
    [line] = (tmp_path / "raw/reviews/place-1.jsonl").read_text().splitlines()
    assert json.loads(line)["text"] == "REVIEW-TEXT"
    assert (tmp_path / "raw/photos/r1-p0.jpg").read_bytes() == b"PHOTO"


def test_keeps_at_most_the_newest_15_photos_of_a_place(tmp_path: Path) -> None:
    store = run(tmp_path, FakeApify(review("new", photos=10), review("old", photos=10)))
    kept = [photo_id for photo_id, _ in store.photos("place-1")]
    assert len(kept) == 15
    assert sum(photo_id.startswith("new") for photo_id in kept) == 10


def test_photos_are_chosen_by_their_own_date_not_the_review_date(tmp_path: Path) -> None:
    edited_today = replace(review(date="2026-12-23"), photos=photos_dated("2023-01-01", 15, "old"))
    last_week = replace(review("r2"), photos=photos_dated("2026-12-15", 1, "new"))
    store = run(tmp_path, FakeApify(edited_today, last_week))
    assert store.photos("place-1")[0] == ("new-p0", "2026-12-15")


def test_a_rerun_that_finds_nothing_for_a_place_keeps_its_raw_reviews(tmp_path: Path) -> None:
    run(tmp_path, FakeApify(review()))
    run(tmp_path, FakeApify(review("r2", place_id="place-2")))
    assert "REVIEW-TEXT" in (tmp_path / "raw/reviews/place-1.jsonl").read_text()


def test_remembers_when_each_places_reviews_were_last_collected(tmp_path: Path) -> None:
    run(tmp_path, FakeApify(review()))
    second = FakeApify(review("r2", place_id="place-2"))
    store = run(tmp_path, second, today=date(2027, 1, 4))
    # Nothing came back for place-1 the second time, so its reviews are still the older ones.
    assert store.collected("place-1") == "2026-12-23"
    assert store.collected("place-2") == "2027-01-04"
    assert store.collected("place-3") is None


def test_warns_about_places_with_no_reviews_and_places_not_asked_for(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = run(tmp_path, FakeApify(review(), review("r2", place_id="stranger")))
    printed = capsys.readouterr().out
    assert "No reviews came back for: Empty Cafe" in printed
    assert "1 review left out" in printed
    assert store.reviews("stranger") == []


def test_a_photo_that_cannot_be_downloaded_is_not_recorded(tmp_path: Path) -> None:
    store = run(tmp_path, FakeApify(review(photos=2)), gone="PHOTO-LINK/0")
    assert store.photos("place-1") == [("r1-p1", "2026-12-19")]


def test_stops_before_spending_if_over_the_monthly_limit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    apify = FakeApify(review(), spent=4.995)  # 2 places x 60 reviews is estimated at $0.012
    with pytest.raises(OverBudget, match="limit"):
        run(tmp_path, apify)
    assert apify.caps == []
    assert "Estimated cost: US$0.012" in capsys.readouterr().out


def test_apify_may_only_charge_what_is_left_this_month(tmp_path: Path) -> None:
    apify = FakeApify(review(), spent=4)
    run(tmp_path, apify)
    assert apify.caps == [1]


def test_prints_reviews_per_place_and_the_real_cost(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, FakeApify(*(review(f"r{n}") for n in range(20))))
    printed = capsys.readouterr().out
    assert "20 reviews" in printed and "Test Noodles" in printed
    assert "0 reviews" in printed and "Empty Cafe" in printed
    assert "US$0.50 per 1,000 reviews" in printed


def test_records_survive_when_the_raw_files_are_deleted(tmp_path: Path) -> None:
    run(tmp_path, FakeApify(review(photos=1)))
    delete_after_asking(tmp_path / "raw", lambda question: "yes")
    with sqlite3.connect(tmp_path / "test.sqlite") as db:
        assert db.execute("SELECT count(*) FROM photos").fetchone() == (1,)
