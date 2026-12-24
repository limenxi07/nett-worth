"""Seam: listings in, the reasons to hide them out, with OneMap replaced by set answers."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from nettworth.aircon import Aircon
from nettworth.areas import HawkerCentre
from nettworth.listings import Listing
from nettworth.onemap import OneMapError, Point
from nettworth.postal_codes import PostalCodeStore, connect, why_hidden

ID = "ChIJ2ZDgUg0Z2jERXUJpEsR0Oto"
STALL = Listing(ID, "Test Noodles", ("Hawker Stall",), 50, 1.28, 103.84, postal_code="069184")
CENTRE = HawkerCentre("Test Centre", 1.28, 103.84, 100, "069184", Aircon.NO)
METRE = 1 / 111_195  # in degrees of latitude


class FakeOneMap:
    def __init__(self, *points: Point) -> None:
        self.points = list(points)
        self.asked: list[str] = []

    def __call__(self, postal_code: str) -> list[Point]:
        self.asked.append(postal_code)
        return self.points


def hidden(folder: Path, listing: Listing, onemap: FakeOneMap, stall: bool = False) -> str | None:
    store = PostalCodeStore(folder / "test.sqlite", onemap)
    return why_hidden(listing, CENTRE if stall else None, store)


@pytest.mark.parametrize(("metres", "is_hidden"), [(0, False), (149, False), (151, True)])
def test_a_place_over_150_m_from_its_postal_code_is_hidden(
    tmp_path: Path, metres: int, is_hidden: bool
) -> None:
    reason = hidden(tmp_path, STALL, FakeOneMap((1.28 + metres * METRE, 103.84)))
    assert (reason is not None) == is_hidden
    if reason:
        assert "151 m" in reason


def test_the_nearest_building_with_the_postal_code_counts(tmp_path: Path) -> None:
    assert hidden(tmp_path, STALL, FakeOneMap((1.4, 103.9), (1.28, 103.84))) is None


def test_without_a_postal_code_a_stall_uses_its_centres_and_others_are_hidden(
    tmp_path: Path,
) -> None:
    onemap, listing = FakeOneMap((1.28, 103.84)), replace(STALL, postal_code="")
    assert hidden(tmp_path, listing, onemap, stall=True) is None
    assert onemap.asked == ["069184"]
    assert "no postal code" in (hidden(tmp_path, listing, onemap) or "")


def test_an_unknown_postal_code_or_a_broken_link_is_hidden(tmp_path: Path) -> None:
    assert "does not know" in (hidden(tmp_path, STALL, FakeOneMap()) or "")
    here = FakeOneMap((1.28, 103.84))
    assert "link" in (hidden(tmp_path, replace(STALL, place_id="bad id"), here) or "")


def test_each_postal_code_is_looked_up_once(tmp_path: Path) -> None:
    onemap = FakeOneMap((1.28, 103.84))
    for _ in range(2):
        hidden(tmp_path, STALL, onemap)
    assert onemap.asked == ["069184"]


def test_signs_in_once_and_keeps_only_exact_matches() -> None:
    sent: list[tuple[str, Any, Any]] = []

    def send(address: str, body: dict[str, str] | None, headers: dict[str, str]) -> Any:
        sent.append((address, body, headers))
        if "getToken" in address:
            return {"access_token": "TOKEN"}
        found = {"LATITUDE": "1.28", "LONGITUDE": "103.84"}
        return {"results": [{**found, "POSTAL": "069184"}, {**found, "POSTAL": "NIL"}]}

    locate = connect("me@example.com", "PASSWORD", send)
    assert locate("069184") == [(1.28, 103.84)]
    locate("069111")
    assert [("getToken" in address) for address, _, _ in sent] == [True, False, False]
    assert sent[1][2] == {"Authorization": "TOKEN"}
    assert all("PASSWORD" not in address for address, _, _ in sent)


@pytest.mark.parametrize("answer", [{"error": "Unauthorized"}, {}])
def test_a_refused_sign_in_is_an_error(answer: dict[str, str]) -> None:
    with pytest.raises(OneMapError, match="ONEMAP_EMAIL"):
        connect("me@example.com", "wrong", lambda *sent: answer)("069184")
