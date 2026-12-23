"""Finding the mall a place is in, with the real areas.yaml."""

from pathlib import Path

import pytest

from nettworth.areas import load_areas, mall_of

MALLS = load_areas(Path(__file__).parent.parent / "areas.yaml").malls


@pytest.mark.parametrize(
    ("address", "postal_code", "mall"),
    [
        ("7 Wallich St, #B2 - 22 / 23 / 24 Rice, Singapore 078884", "078884", "Guoco Tower"),
        ("7 Wallich St, B2-33 Dim Sum, Singapore 078884", "078884", "Guoco Tower"),
        ("100 Tras St, #02-14A Noodles, Singapore 079027", "079027", "100AM"),
        ("100 Tras St, #03-K1 Sushi, Singapore 079027", "079027", "100AM"),
        ("5 Wallich St, #01 - 20 Cafe, Singapore 078883", "078883", None),  # ground floor
        ("5 Straits View, #04-02 Grill, Singapore 018935", "018935", None),  # faces a garden
        ("1 Raffles Pl, L61-62 Bar, Singapore 048616", "048616", None),  # far above the mall
        ("1 Raffles Pl, Cafe, Singapore 048616", "048616", None),  # no unit number
        ("9 Club St, #02-01 Bistro, Singapore 069400", "069400", None),  # not in a mall
    ],
)
def test_finds_the_mall_only_on_its_air_conditioned_floors(
    address: str, postal_code: str, mall: str | None
) -> None:
    assert mall_of(address, postal_code, MALLS) == mall
