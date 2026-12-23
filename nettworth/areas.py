"""The area the app covers, read from areas.yaml."""

import re
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import yaml

from nettworth.aircon import Aircon

EARTH_RADIUS_M = 6_371_000
UNIT = re.compile(r"(?<!\w)(B?)0*(\d{1,2})\s*-\s*\w*\d")  # "#02-14A", "B2-33", "#03-K1"


@dataclass(frozen=True)
class Circle:
    name: str
    lat: float
    lon: float
    radius_m: float

    def contains(self, lat: float, lon: float) -> bool:
        return distance_m(self.lat, self.lon, lat, lon) <= self.radius_m


@dataclass(frozen=True)
class HawkerCentre(Circle):
    postal_code: str
    aircon: Aircon  # for every stall in it. Unknown if it could not be confirmed
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class Mall:
    name: str
    postal_codes: tuple[str, ...]
    floors: tuple[str, ...]  # the air-conditioned ones, such as "B1" and "2"


@dataclass(frozen=True)
class Areas:
    stations: tuple[Circle, ...]
    hawker_centres: tuple[HawkerCentre, ...]
    malls: tuple[Mall, ...]


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance over the Earth's surface (haversine formula)."""
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))


def load_areas(path: Path) -> Areas:
    data = yaml.safe_load(path.read_text())
    return Areas(
        stations=tuple(Circle(**s) for s in data["stations"]),
        hawker_centres=tuple(
            HawkerCentre(
                **{**c, "aliases": tuple(c.get("aliases", ())), "aircon": Aircon(c["aircon"])}
            )
            for c in data["hawker_centres"]
        ),
        malls=tuple(
            Mall(m["name"], tuple(m["postal_codes"]), tuple(m["floors"])) for m in data["malls"]
        ),
    )


def mall_of(address: str, postal_code: str, malls: tuple[Mall, ...]) -> str | None:
    """Name the mall this address is in, if the unit is on one of its air-conditioned floors."""
    unit = UNIT.search(address)
    floor = "".join(unit.groups()) if unit else None
    for mall in malls:
        if postal_code in mall.postal_codes and floor in mall.floors:
            return mall.name
    return None
