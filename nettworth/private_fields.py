"""Fails the build if the repository would hold review text, reviewers' names or their photos.

`public_fields.py` checks the finished site. This checks every file Git keeps, or would keep,
because the repository is public too and deleted files stay in its history (spec 6.4 and 8.2).
"""

import json
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).parent.parent
# Written the way `_plain` writes them, so "reviewText" and "review_text" are both found.
PRIVATE = {
    "text", "reviewtext", "texttranslated", "translation", "userreviews", "ownerresponse",
    "reviewer", "reviewername", "author", "authorname", "authorurl", "username", "profilelink",
    "profileurl", "photo", "photos", "photolink", "photolinks", "photourl", "image", "images",
    "imageurl",
}  # fmt: skip
# Fields with one of those names that were checked by hand and hold nothing private.
CHECKED = {("eval/aircon/readings.json", "photos")}  # the AI's answers, such as "Unknown"
PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".avif"}
RECORDS = {".sqlite", ".sqlite3", ".db", ".jsonl", ".csv"}  # what the scrapers and stores write
INVENTED = "eval/menus/generated/"  # menus drawn by this project, not anyone's photos


def main() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.split("\0")  # fmt: skip
    found = private_data(ROOT, filter(None, listed))
    if found:
        sys.exit("\n".join(["These must not be in the repository:", *found]))
    print("No file in the repository has a field for review text, reviewers or photos.")


def private_data(root: Path, names: Iterable[str]) -> list[str]:
    """What is wrong with these files, named from the root of the repository."""
    found = []
    for name in names:
        path = root / name
        kind = path.suffix.lower()
        if name.startswith(INVENTED) or not path.exists():  # deleted, but not committed yet
            continue
        if kind in PICTURES:
            found.append(f"{name}: a picture")
        elif kind in RECORDS:
            found.append(f"{name}: may hold raw data")
        elif kind in {".json", ".yaml", ".yml"}:
            content = path.read_text(encoding="utf-8")
            data = json.loads(content) if kind == ".json" else yaml.safe_load(content)
            keys = sorted({key for key in _keys(data) if _plain(key) in PRIVATE})
            found += [f"{name}: the field {key}" for key in keys if (name, key) not in CHECKED]
    return found


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, inside in value.items():
            yield str(key)
            yield from _keys(inside)
    elif isinstance(value, list):
        for inside in value:
            yield from _keys(inside)


def _plain(key: str) -> str:
    return re.sub(r"[^a-z]", "", key.lower())


if __name__ == "__main__":
    main()
