"""The raw review text and photos, and `make clean-raw`, which deletes them after asking.

They are kept until slice 0 ends, so its tickets can all work on the same reviews.
"""

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from nettworth.reviews import Photo, Review

RAW = Path(__file__).parent.parent / "data" / "raw"


def save_reviews(reviews: list[Review], folder: Path, place_id: str) -> None:
    path = _reviews_file(folder, place_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(asdict(review), ensure_ascii=False) + "\n" for review in reviews]
    path.write_text("".join(lines), encoding="utf-8")


def load_reviews(folder: Path, place_id: str) -> list[Review]:
    """The place's reviews with their text, or none if they were never fetched or are deleted."""
    path = _reviews_file(folder, place_id)
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as lines:
        rows = [json.loads(line) for line in lines]
    return [
        Review(**{**row, "photos": tuple(Photo(**photo) for photo in row["photos"])})
        for row in rows
    ]


def photo_file(folder: Path, photo_id: str) -> Path:
    return folder / "photos" / f"{photo_id}.jpg"


def stored_photos(folder: Path, place_id: str) -> list[Photo]:
    """The photos in the place's reviews that were downloaded and are not deleted."""
    photos = {
        photo.photo_id: photo
        for review in load_reviews(folder, place_id)
        for photo in review.photos
    }
    return [photo for photo in photos.values() if photo_file(folder, photo.photo_id).exists()]


def _reviews_file(folder: Path, place_id: str) -> Path:
    return folder / "reviews" / f"{place_id}.jsonl"


def delete_after_asking(folder: Path, ask: Callable[[str], str] = input) -> int:
    """Delete every raw file if the answer is "yes". Returns how many were deleted."""
    paths = [path for path in folder.rglob("*") if path.is_file()]
    if not paths:
        return 0
    size_mb = sum(path.stat().st_size for path in paths) / 1_000_000
    question = (
        f"Permanently delete {len(paths)} raw files ({size_mb:.0f} MB) in {folder}?\n"
        "Records in SQLite are kept. Type yes to delete: "
    )
    if ask(question).strip().lower() != "yes":
        return 0
    for path in paths:
        path.unlink()
    return len(paths)


if __name__ == "__main__":
    print(f"{delete_after_asking(RAW)} raw files deleted")
