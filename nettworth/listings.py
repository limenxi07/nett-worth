"""A listing: one business as Google Maps describes it."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Listing:
    place_id: str
    name: str
    categories: tuple[str, ...]
    review_count: int
    lat: float
    lon: float
    address: str = ""
    postal_code: str = ""
    rating: float | None = None
    price_level: str = ""
    maps_link: str = ""
    menu_link: str = ""
    website: str = ""
    photo_links: tuple[str, ...] = ()
    hours: dict[str, list[str]] = field(default_factory=dict)
    closed: bool = False  # Google marks the business itself as closed, not just shut today
    popular_times: dict[str, dict[str, int]] = field(default_factory=dict)
    collected: str = ""  # the date it was read from Google Maps
