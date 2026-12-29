"""Checks that places.json is what schema.json says it is. `npm run build` runs this (spec story 12)."""

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


def main() -> None:
    folder = Path(sys.argv[1])
    data, schema = (
        json.loads((folder / name).read_text(encoding="utf-8"))
        for name in ("places.json", "schema.json")
    )
    found = list(mistakes(data, schema))
    if found:
        sys.exit("\n".join(["places.json does not match schema.json:", *found]))
    print(f"places.json in {folder} matches schema.json.")


def mistakes(data: Any, schema: dict[str, Any]) -> Iterator[str]:
    """Where the data does not match, such as "places.3.spend.band: ..."."""
    Draft202012Validator.check_schema(schema)
    # Without the format checker, "format": "date" is only a comment.
    checker = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    for error in checker.iter_errors(data):
        where = ".".join(map(str, error.absolute_path)) or "the file"
        # Cut short, because a message can quote a whole menu.
        yield f"  {where}: {error.message[:200]}"


if __name__ == "__main__":
    main()
