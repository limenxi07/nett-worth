"""The photos behind items that wait for the owner. `make refresh` deletes all its other photos.

They stay on this computer, in `data/`, which Git ignores. Each is deleted once its item is
answered. The trial's own photos in `data/raw` are only read here, never deleted.
"""

import shutil
from collections.abc import Collection, Iterable
from pathlib import Path

from nettworth.raw import photo_file

KEPT = Path(__file__).parent.parent / "data" / "review"


def keep_photos(needed: Collection[str], run: Path, kept: Path) -> None:
    """Copy these photos from a refresh that is about to delete them."""
    for photo in needed:
        file, copy = photo_file(run, photo), photo_file(kept, photo)
        if file.exists() and not copy.exists():
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, copy)


def delete_unneeded(needed: Collection[str], kept: Path) -> None:
    names = {photo_file(kept, photo).name for photo in needed}
    for file in (kept / "photos").glob("*"):
        if file.name not in names:
            file.unlink()


def find_photo(photo: str, folders: Iterable[Path]) -> Path | None:
    return next((file for one in folders if (file := photo_file(one, photo)).exists()), None)
