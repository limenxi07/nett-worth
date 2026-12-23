"""Seam 4: a second collection run, with the scraper replaced by invented files."""

from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nettworth import collect
from nettworth.areas import Areas, load_areas
from nettworth.listings import Listing
from nettworth.store import ListingStore
from tests.test_store import TODAY, row, write

AREAS = load_areas(Path(__file__).parent.parent / "areas.yaml")


class FakeGoogle:
    """Searching finds `searched`. Looking places up by name finds `by_name`."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.searched: list[dict[str, Any]] = []
        self.by_name: list[dict[str, Any]] = []
        self.looked_up: list[str] = []

    def search(self, areas: Areas, folder: Path) -> Path:
        return write(self.folder / "search.jsonl", *self.searched)

    def look_up(self, listings: list[Listing], folder: Path) -> Path:
        self.looked_up = [listing.place_id for listing in listings]
        return write(self.folder / "by_name.jsonl", *self.by_name)


@pytest.fixture
def google(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeGoogle:
    fake = FakeGoogle(tmp_path)
    monkeypatch.setattr(collect, "scrape_stalls", fake.search)
    monkeypatch.setattr(collect, "scrape_area", fake.search)
    monkeypatch.setattr(collect, "scrape_by_name", fake.look_up)
    return fake


@pytest.fixture
def store(tmp_path: Path) -> ListingStore:
    """Holds two stalls that qualify and one with too few reviews."""
    store = ListingStore(tmp_path / "test.sqlite")
    rows = [row(place_id="a"), row(place_id="b"), row(place_id="tiny", review_count=1)]
    store.replace_from([write(tmp_path / "first.jsonl", *rows)], TODAY)
    return store


def saved(store: ListingStore) -> dict[str, bool]:
    return {listing.place_id: listing.closed for listing in store.all()}


def test_an_open_place_the_search_missed_is_kept(store: ListingStore, google: FakeGoogle) -> None:
    google.searched, google.by_name = [row(place_id="a")], [row(place_id="b")]
    collect.collect_listings(store, AREAS, TODAY)
    assert google.looked_up == ["b"]  # not "tiny", which never qualified
    assert saved(store) == {"a": False, "b": False}


def test_a_place_that_has_closed_is_marked_closed(store: ListingStore, google: FakeGoogle) -> None:
    google.searched = [row(place_id="a")]
    google.by_name = [row(place_id="b", status="CLOSED", open_hours=None)]
    collect.collect_listings(store, AREAS, TODAY)
    assert saved(store) == {"a": False, "b": True}


def test_a_place_google_no_longer_has_is_dropped(store: ListingStore, google: FakeGoogle) -> None:
    google.searched, google.by_name = [row(place_id="a")], [row(place_id="a")]
    collect.collect_listings(store, AREAS, TODAY)
    assert saved(store) == {"a": False}


def test_nothing_is_looked_up_when_the_search_finds_everything(
    store: ListingStore, google: FakeGoogle
) -> None:
    google.searched = [row(place_id="a"), row(place_id="b")]
    collect.collect_listings(store, AREAS, TODAY)
    assert google.looked_up == []
