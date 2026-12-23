"""The aircon rules: turn what reviews and photos say into one answer (spec 6.7)."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

FEWEST_PIECES = 2
AGREEMENT_PERCENT = 80


class Aircon(StrEnum):
    YES = "Yes"
    NO = "No"
    PARTIAL = "Partial"  # has both air-conditioned and other seating
    UNKNOWN = "Unknown"


@dataclass(frozen=True)
class AirconAnswer:
    answer: Aircon
    reviews: int  # how many reviews and photos were evidence
    photos: int


def decide_aircon(
    reviews: Sequence[Aircon], photos: Sequence[Aircon], centre: Aircon | None = None
) -> AirconAnswer:
    """Each review or photo gives one piece of evidence; Unknown ones are not evidence.

    `centre` is the value for the whole hawker centre a stall is in. It always wins.
    """
    from_reviews: Counter[Aircon] = Counter(value for value in reviews if value != Aircon.UNKNOWN)
    from_photos: Counter[Aircon] = Counter(value for value in photos if value != Aircon.UNKNOWN)
    answer = centre if centre is not None else _agreed(from_reviews, from_photos)
    return AirconAnswer(answer, from_reviews.total(), from_photos.total())


def _agreed(from_reviews: Counter[Aircon], from_photos: Counter[Aircon]) -> Aircon:
    everything = from_reviews + from_photos
    if everything.total() < FEWEST_PIECES:
        return Aircon.UNKNOWN
    answer, count = everything.most_common(1)[0]
    if count * 100 < AGREEMENT_PERCENT * everything.total():
        return Aircon.UNKNOWN
    # Many reviews must not drown out a few photos that say otherwise, or the reverse. So each
    # source that has evidence must have this as its most common answer too.
    for source in (from_reviews, from_photos):
        if source and source[answer] < max(source.values()):
            return Aircon.UNKNOWN
    return answer
