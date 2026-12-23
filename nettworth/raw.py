"""`make clean-raw`: the folder of raw review text and photos, which is only ever temporary."""

import time
from pathlib import Path

RAW = Path(__file__).parent.parent / "data" / "raw"
MAX_AGE_S = 7 * 24 * 60 * 60


def delete_expired(folder: Path) -> int:
    """Delete files more than 7 days old. Every collection command calls this first."""
    oldest_allowed = time.time() - MAX_AGE_S
    return _delete([path for path in _files(folder) if path.stat().st_mtime < oldest_allowed])


def delete_all(folder: Path) -> int:
    return _delete(_files(folder))


def _files(folder: Path) -> list[Path]:
    return [path for path in folder.rglob("*") if path.is_file()]


def _delete(paths: list[Path]) -> int:
    for path in paths:
        path.unlink()
    return len(paths)


if __name__ == "__main__":
    print(f"{delete_all(RAW)} raw files deleted")
