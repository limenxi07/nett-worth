"""The area the app covers, read from areas.yaml."""

from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import yaml

from nettworth.aircon import Aircon

EARTH_RADIUS_M = 6_371_000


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
class Areas:
    stations: tuple[Circle, ...]
    hawker_centres: tuple[HawkerCentre, ...]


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
    )
