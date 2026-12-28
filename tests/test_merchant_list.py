"""Seam: the official voucher list's file, as it is fetched, and what is kept of it."""

import gzip
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nettworth.cdc_vouchers import Merchant
from nettworth.merchant_list import MerchantListError, MerchantStore, update_merchants

TODAY = date(2026, 12, 28)


def merchant(name: str | None = "TEST NOODLES", unit: str = " #01-01,", **changes: Any) -> dict[str, Any]:
    """One merchant, as the list writes it."""
    return {
        "id": "merchant_1",
        "name": name,
        "address": f"7 Maxwell Road,{unit}  S069111;",
        "postalCode": "069111",
        "type": "HAWKER_HEARTLAND_MERCHANT",
        "LAT": 1.2793,
        **changes,
    }


def file(*merchants: dict[str, Any]) -> bytes:
    data = {"lastUpdated": "28 Dec 2026", "locations": merchants}
    return gzip.compress(json.dumps(data).encode())


@pytest.fixture
def store(tmp_path: Path) -> MerchantStore:
    return MerchantStore(tmp_path / "test.sqlite")


def test_keeps_each_merchant_and_the_day_it_was_fetched(store: MerchantStore) -> None:
    assert store.checked() is None
    update_merchants(lambda: file(merchant(), merchant("NO UNIT", "")), store, TODAY)
    assert store.at("069111") == [
        Merchant("TEST NOODLES", "069111", "#01-01"),
        Merchant("NO UNIT", "069111", None),
    ]
    assert store.at("069184") == []
    assert store.checked() == "2026-12-28"


def test_a_new_list_replaces_the_old_one(store: MerchantStore) -> None:
    update_merchants(lambda: file(merchant("GONE")), store, TODAY)
    update_merchants(lambda: file(merchant("NEW")), store, date(2027, 1, 28))
    assert [one.name for one in store.at("069111")] == ["NEW"]
    assert store.checked() == "2027-01-28"


def test_a_merchant_with_no_name_or_postal_code_is_left_out(store: MerchantStore) -> None:
    gaps = (merchant(name=None), merchant(postalCode=None))
    assert update_merchants(lambda: file(merchant(), *gaps), store, TODAY) == 1


def test_a_list_that_lost_over_half_its_merchants_is_not_believed(store: MerchantStore) -> None:
    update_merchants(lambda: file(*[merchant()] * 4), store, TODAY)
    with pytest.raises(MerchantListError, match="1 merchants, and the last one had 4"):
        update_merchants(lambda: file(merchant()), store, date(2027, 1, 28))
    assert (len(store.at("069111")), store.checked()) == (4, "2026-12-28")
    assert update_merchants(lambda: file(*[merchant()] * 2), store, TODAY) == 2


def refused() -> bytes:
    raise OSError("HTTP Error 403: Forbidden")


@pytest.mark.parametrize(
    "fetch",
    [
        refused,
        lambda: b"<html>Moved</html>",
        lambda: file(merchant())[:-20],  # cut off
        lambda: file(),
        lambda: file({"name": "TEST NOODLES"}),  # in another form than before
    ],
)
def test_a_list_that_cannot_be_read_keeps_the_old_one(store: MerchantStore, fetch: Any) -> None:
    update_merchants(lambda: file(merchant()), store, TODAY)
    with pytest.raises(MerchantListError):
        update_merchants(fetch, store, date(2027, 1, 28))
    assert (len(store.at("069111")), store.checked()) == (1, "2026-12-28")
