"""`make vouchers`: fetch the official list of hawkers and shops that take CDC vouchers. Uses no AI.

It is the file that https://www.gowhere.gov.sg/cdcvouchers loads. GovTech runs that site, and gave
the owner permission to use it (see `.scratch/mvp/issues/20-cdc-vouchers.md`). `make refresh` fetches
it too. If the site refuses, leave it alone: nothing here tries to get around a block.
"""

import gzip
import json
import sqlite3
import sys
import zlib
from collections.abc import Callable
from datetime import date
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

from nettworth.cdc_vouchers import Merchant
from nettworth.place_facts import unit_in

ROOT = Path(__file__).parent.parent
LIST = "https://prd-tmp.cdn.gowhere.gov.sg/assets/cdcvouchersgowhere/data.gzip"

FEWEST_LEFT_PERCENT = 50  # of the last list. With fewer, part of the new one must be missing


class MerchantListError(Exception):
    pass


class MerchantStore:
    """Keeps the last list fetched in SQLite."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS cdc_merchants (name TEXT NOT NULL, "
            "postal_code TEXT NOT NULL, unit_number TEXT, checked TEXT NOT NULL)"
        )

    def replace(self, merchants: list[Merchant], checked: date) -> None:
        with self._db:
            self._db.execute("DELETE FROM cdc_merchants")
            self._db.executemany(
                "INSERT INTO cdc_merchants VALUES (?, ?, ?, ?)",
                [(m.name, m.postal_code, m.unit_number, checked.isoformat()) for m in merchants],
            )

    def at(self, postal_code: str | None) -> list[Merchant]:
        rows = self._db.execute(
            "SELECT name, postal_code, unit_number FROM cdc_merchants WHERE postal_code = ? "
            "ORDER BY rowid",
            (postal_code,),
        )
        return [Merchant(*row) for row in rows]

    def count(self) -> int:
        total: int = self._db.execute("SELECT count(*) FROM cdc_merchants").fetchone()[0]
        return total

    def checked(self) -> str | None:
        """The day the list was fetched, or None if it never was."""
        day: str | None = self._db.execute("SELECT max(checked) FROM cdc_merchants").fetchone()[0]
        return day


def main() -> None:
    store = MerchantStore(ROOT / "data" / "nettworth.sqlite")
    try:
        count = update_merchants(fetch_list, store, date.today())
    except MerchantListError as error:
        sys.exit(f"{error}\nNothing was changed.")
    print(f"{count:,} merchants are on the official list. Now run `make places`.")


def fetch_list() -> bytes:
    with urlopen(LIST, timeout=60) as answer:
        body: bytes = answer.read()
    return body


def update_merchants(fetch: Callable[[], bytes], store: MerchantStore, today: date) -> int:
    """Replace the stored list. If the new one cannot be read, the old one stays."""
    try:
        merchants = [
            Merchant(one["name"], one["postalCode"], unit_in(one["address"]))
            for one in json.loads(gzip.decompress(fetch()))["locations"]
            if one["name"] and one["postalCode"]
        ]
    except (OSError, HTTPException, EOFError, zlib.error, ValueError, KeyError, TypeError) as error:
        raise MerchantListError(f"The official voucher list could not be read: {error}") from error
    if not merchants:
        raise MerchantListError("The official voucher list is empty, so something is wrong.")
    if len(merchants) * 100 < store.count() * FEWEST_LEFT_PERCENT:
        raise MerchantListError(
            f"The official voucher list has {len(merchants):,} merchants, and the last one had "
            f"{store.count():,}, so something is wrong."
        )
    store.replace(merchants, today)
    return len(merchants)


if __name__ == "__main__":
    main()
