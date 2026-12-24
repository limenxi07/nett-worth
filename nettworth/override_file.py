"""Changes `overrides.yaml` for the review screen, and leaves what the owner typed as it is."""

import json
import textwrap
from collections.abc import Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml

from nettworth.menus import same_dish
from nettworth.overrides import DISH_SETTINGS, LISTS, load_entries, parse

Entry = dict[str, Any]
DISHES = "menu.dishes"


def entry_id(entry: Mapping[str, Any]) -> str:
    """Names one entry. It changes with the entry, so an old page cannot undo a newer answer."""
    return sha256(json.dumps(entry, default=str, sort_keys=True).encode()).hexdigest()[:16]


def save_entries(file: Path, entries: Sequence[Entry]) -> None:
    """Write these entries. Any that is already in the file keeps its text, comments included."""
    text = file.read_text(encoding="utf-8") if file.exists() else ""
    head, blocks, indent = _split(text, load_entries(file))
    parts = [
        blocks.get(entry_id(one)) or textwrap.indent(_dump(one), indent) for one in entries
    ]
    new = head + "".join(parts)
    if not _holds(new, entries):  # the owner's layout cannot be mixed with this one, such as "[]"
        new = head + "".join(map(_dump, entries))
    staged = file.with_name(f"{file.name}.new")
    staged.write_text(new, encoding="utf-8")
    staged.replace(file)  # in one step, so a crash cannot leave half a file


def _split(text: str, entries: Sequence[Entry]) -> tuple[str, dict[str, str], str]:
    """The comments at the top, the text of each entry with the comments right above it, and the
    spaces before each "-"."""
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    node = yaml.compose(text)
    starts = [one.start_mark.line for one in node.value] if node else []
    for number, start in enumerate(starts[1:], 1):
        while lines[start - 1].lstrip().startswith("#"):
            start -= 1
        starts[number] = start
    first = starts[0] if starts else len(lines)
    head = "".join(line for line in lines[:first] if line.strip()[:1] in ("#", ""))
    blocks = {
        entry_id(entry): "".join(lines[start:end])
        for entry, start, end in zip(entries, starts, [*starts[1:], len(lines)], strict=False)
    }
    indent = lines[first][: -len(lines[first].lstrip())] if starts else ""
    return head, blocks, indent


def _dump(entry: Entry) -> str:
    return yaml.safe_dump([entry], allow_unicode=True, sort_keys=False, width=1000)


def _holds(text: str, entries: Sequence[Entry]) -> bool:
    try:
        return (parse(text) or []) == list(entries)
    except (yaml.YAMLError, TypeError, ValueError):
        return False


def add_answer(entries: Sequence[Entry], answer: Entry) -> list[Entry]:
    """Add an answer to an item. It replaces the last answer to that item, and anything another
    entry says about the same fields, because a field can be in only one entry."""
    kept: list[Entry] = []
    for entry in entries:
        if entry["place_id"] != answer["place_id"]:
            kept.append(entry)
        elif not same_item(entry.get("item"), answer["item"]):
            left = _without(entry, answer)
            kept += [left] if left else []
    return [*kept, answer]


def same_item(one: Mapping[str, Any] | None, other: Mapping[str, Any] | None) -> bool:
    if not one or not other:
        return False
    names = [sorted(map(same_dish, item.get("dishes", ()))) for item in (one, other)]
    return one.get("kind") == other.get("kind") and names[0] == names[1]


def _without(entry: Entry, answer: Entry) -> Entry | None:
    """The entry with only what the answer does not say, or None if that leaves nothing."""
    left = deepcopy(entry)
    if "hide" in answer:
        left.pop("hide", None)
    paths = [["change", field] for field in answer.get("change", {}) if field not in LISTS]
    for dish, fields in answer.get("change", {}).get(DISHES, {}).items():
        paths += [["change", DISHES, dish, field] for field in fields]
    for dish in answer["item"].get("dishes", ()):  # the answer says which of these are shown
        paths += [["change", DISHES, dish, setting] for setting in DISH_SETTINGS]
    for path in paths:
        if _get(left, path) is not None:
            _put(left, path, None)
    return entry if left == entry else _if_not_empty(left)


def set_field(entries: Sequence[Entry], new: Entry, field: str, value: Any) -> list[Entry]:
    """Correct one field of a place, or stop correcting it if `value` is None.

    It is changed where it already is, if it is. `new` is the entry to add it to if it is not: the
    place's ID, name and today's date.
    """
    return _set(entries, new, [field] if field == "hide" else ["change", field], value)


def set_dish(
    entries: Sequence[Entry], new: Entry, dish: str, field: str, value: Any
) -> list[Entry]:
    """The same for a field of one dish, by its name on the menu."""
    return _set(entries, new, ["change", DISHES, dish, field], value)


def _set(entries: Sequence[Entry], new: Entry, path: Sequence[str], value: Any) -> list[Entry]:
    for number, entry in enumerate(entries):
        if entry["place_id"] == new["place_id"] and _get(entry, path) is not None:
            changed = _if_not_empty({**_put(deepcopy(entry), path, value), "date": new["date"]})
            return [*entries[:number], *([changed] if changed else []), *entries[number + 1 :]]
    return list(entries) if value is None else [*entries, _put(deepcopy(new), path, value)]


def _key(inside: Mapping[str, Any], name: str) -> str:
    """The key as the owner typed it: dish names match whatever their capitals and word order."""
    return next((one for one in inside if same_dish(str(one)) == same_dish(name)), name)


def _get(entry: Any, path: Sequence[str]) -> Any:
    for name in path:
        entry = entry.get(_key(entry, name)) if isinstance(entry, dict) else None
    return entry


def _put(entry: Entry, path: Sequence[str], value: Any) -> Entry:
    """Set the value at the end of the path. None removes it, and any group that leaves empty."""
    name, *rest = path
    key = _key(entry, name)
    if rest:
        value = _put(entry.get(key) or {}, rest, value) or None
    if value is None:
        entry.pop(key, None)
    else:
        entry[key] = value
    return entry


def _if_not_empty(entry: Entry) -> Entry | None:
    """An entry that no longer changes anything is dropped, so that its item is asked again."""
    if not entry.get("change"):
        entry.pop("change", None)
    return entry if "change" in entry or "hide" in entry else None
