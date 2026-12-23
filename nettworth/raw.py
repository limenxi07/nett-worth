"""`make clean-raw`: delete the raw review text and photos, after asking.

They are kept until slice 0 ends, so its tickets can all work on the same reviews.
"""

from collections.abc import Callable
from pathlib import Path

RAW = Path(__file__).parent.parent / "data" / "raw"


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
