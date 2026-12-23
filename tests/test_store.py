"""Seam 2: a scraper output file in, stored listings out. All rows are invented."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nettworth.store import ListingStore

TODAY = date(2026, 12, 23)


def row(**changes: Any) -> dict[str, Any]:
    """One line of gosom output, in the shape v1.32.0 writes."""
    return {
        "place_id": "id-1",
        "title": "Test Noodles",
        "category": "Hawker Stall",
        "categories": ["Hawker Stall", "Cafe"],
        "address": "7 Test Rd, #01-01, Singapore 069111",
        "complete_address": {"postal_code": "069111", "city": "Singapore"},
        "latitude": 1.2793,
        "longtitude": 103.8467,  # the scraper's own spelling
        "review_count": 212,
        "review_rating": 3.8,
        "price_range": "$1–10",
        "status": "",
        "link": "https://www.google.com/maps/place/Test+Noodles",
        "web_site": "https://example.com",
        "menu": {"link": "https://example.com/menu", "source": "example.com"},
        "thumbnail": "https://example.com/thumb.jpg",
        "images": [{"title": "Menu", "image": "https://example.com/menu.jpg"}],
        "open_hours": {"Monday": ["9 am–2:30 pm"]},
        "popular_times": {"Monday": {"12": 80}},
        "owner": {"id": "1", "name": "OWNER-NAME", "link": ""},
        "user_reviews": [
            {
                "Name": "REVIEWER-NAME",
                "Description": "REVIEW-TEXT",
                "author_url": "https://example.com/PROFILE-LINK",
                "Images": ["https://example.com/REVIEW-PHOTO"],
            }
        ],
        **changes,
    }


def write(path: Path, *rows: dict[str, Any]) -> Path:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


@pytest.fixture
def store(tmp_path: Path) -> ListingStore:
    return ListingStore(tmp_path / "test.sqlite")


def test_stores_every_field_the_app_needs(store: ListingStore, tmp_path: Path) -> None:
    store.replace_from([write(tmp_path / "raw.jsonl", row())], TODAY)

    [saved] = store.all()
    assert (saved.name, saved.categories) == ("Test Noodles", ("Hawker Stall", "Cafe"))
    assert (saved.lat, saved.lon, saved.postal_code) == (1.2793, 103.8467, "069111")
    assert (saved.review_count, saved.rating, saved.price_level) == (212, 3.8, "$1–10")
    assert saved.address == "7 Test Rd, #01-01, Singapore 069111"
    assert saved.website == "https://example.com"
    assert saved.menu_link == "https://example.com/menu"
    assert saved.photo_links == ("https://example.com/thumb.jpg", "https://example.com/menu.jpg")
    assert saved.hours == {"Monday": ["9 am–2:30 pm"]}
    assert saved.popular_times == {"Monday": {"12": 80}}
    assert saved.collected == "2026-12-23"


def test_a_place_found_by_two_searches_is_stored_once(store: ListingStore, tmp_path: Path) -> None:
    first = write(tmp_path / "a.jsonl", row(), row())
    second = write(tmp_path / "b.jsonl", row(), row(place_id="id-2"))
    store.replace_from([first, second], TODAY)
    assert [saved.place_id for saved in store.all()] == ["id-1", "id-2"]


def test_reviewer_and_owner_details_are_never_stored(store: ListingStore, tmp_path: Path) -> None:
    store.replace_from([write(tmp_path / "raw.jsonl", row())], TODAY)
    database = (tmp_path / "test.sqlite").read_bytes()
    assert b"Test Noodles" in database
    for private in (b"REVIEWER-NAME", b"REVIEW-TEXT", b"PROFILE-LINK", b"REVIEW-PHOTO", b"OWNER"):
        assert private not in database


def test_missing_details_stay_unknown(store: ListingStore, tmp_path: Path) -> None:
    empty = row(images=None, thumbnail="", popular_times=None, open_hours=None, review_rating=0)
    store.replace_from([write(tmp_path / "raw.jsonl", empty)], TODAY)
    [saved] = store.all()
    assert (saved.rating, saved.photo_links, saved.hours, saved.popular_times) == (None, (), {}, {})


@pytest.mark.parametrize(
    ("status", "closed"),
    [("CLOSED", True), ("", False), ("Brunch", False), ("Closed ⋅ Opens 12 pm Tue", False)],
)
def test_reads_whether_google_marks_the_business_closed(
    store: ListingStore, tmp_path: Path, status: str, closed: bool
) -> None:
    store.replace_from([write(tmp_path / "raw.jsonl", row(status=status))], TODAY)
    assert store.all()[0].closed is closed


def test_a_broken_file_keeps_the_previous_listings(store: ListingStore, tmp_path: Path) -> None:
    store.replace_from([write(tmp_path / "good.jsonl", row())], TODAY)
    broken = write(tmp_path / "broken.jsonl", row(place_id="id-2"))
    broken.write_text(broken.read_text() + "{cut off")
    with pytest.raises(json.JSONDecodeError):
        store.replace_from([broken], TODAY)
    assert [saved.place_id for saved in store.all()] == ["id-1"]
