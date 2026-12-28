"""The aircon rules: turn what reviews and photos say into one answer (spec 6.7)."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

FEWEST_TO_OVERRULE = 2  # one misread photo must not contradict what is usual for the building
AGREEMENT_PERCENT = 80
NEWEST = 3  # if this many of the newest pieces agree, older ones cannot overrule them


class Aircon(StrEnum):
    YES = "Yes"
    NO = "No"
    PARTIAL = "Partial"  # has both air-conditioned and other seating
    UNKNOWN = "Unknown"


class AirconSource(StrEnum):
    """Where an answer came from, if not from the place's own reviews and photos."""

    HAWKER_CENTRE = "Usual for its hawker centre"
    MALL = "Usual for its mall"


@dataclass(frozen=True)
class Evidence:
    """What one review or photo says. Unknown means it says nothing, so it is not counted."""

    date: str | None  # such as "2026-12-24", or None for a photo with no date
    aircon: Aircon


@dataclass(frozen=True)
class AirconAnswer:
    answer: Aircon
    reviews: int  # how many reviews and photos were evidence
    photos: int


def decide_aircon(
    reviews: Sequence[Evidence], photos: Sequence[Evidence], default: Aircon | None = None
) -> AirconAnswer:
    """`default` is what is usual for the building: No in a hawker centre, Yes in a mall.

    It is None for a place in neither.
    """
    reviews = [piece for piece in reviews if piece.aircon is not Aircon.UNKNOWN]
    photos = [piece for piece in photos if piece.aircon is not Aircon.UNKNOWN]
    answer = _decide(reviews, photos)
    if default is not None and not _overrules(answer, default, len(reviews) + len(photos)):
        answer = default
    return AirconAnswer(answer, len(reviews), len(photos))


def _overrules(answer: Aircon, default: Aircon, pieces: int) -> bool:
    """Whether a place's own evidence is enough to replace the default."""
    if answer is Aircon.UNKNOWN:
        return False
    if (default, answer) == (Aircon.YES, Aircon.PARTIAL):
        return True  # not a contradiction: it adds that there are also seats outside
    return pieces >= FEWEST_TO_OVERRULE


def _decide(reviews: Sequence[Evidence], photos: Sequence[Evidence]) -> Aircon:
    if not reviews and not photos:
        return Aircon.UNKNOWN
    from_reviews = Counter(piece.aircon for piece in reviews)
    from_photos = Counter(piece.aircon for piece in photos)

    newest = _newest_agree([*reviews, *photos])
    if newest in (Aircon.NO, Aircon.PARTIAL):
        return newest
    if newest is Aircon.YES:
        # Aircon may have been installed since, so older No evidence no longer counts. Older
        # Partial evidence does: a new photo of the room cannot show the tables outside.
        del from_reviews[Aircon.NO], from_photos[Aircon.NO]

    for answer in (Aircon.YES, Aircon.NO, Aircon.PARTIAL):
        if _agree(from_reviews, from_photos, {answer}):
            return answer
    # Yes and Partial do not contradict each other: both mean there is an air-conditioned room.
    if _agree(from_reviews, from_photos, {Aircon.YES, Aircon.PARTIAL}):
        return Aircon.PARTIAL
    return Aircon.UNKNOWN


def _newest_agree(pieces: Sequence[Evidence]) -> Aircon | None:
    """What the newest pieces say if they all agree. Undated pieces cannot be the newest."""
    dated = sorted((p.date for p in pieces if p.date), reverse=True)
    if len(dated) < NEWEST:
        return None
    # Pieces from the same day as the last one are included, as none of them is newer.
    said = {p.aircon for p in pieces if p.date and p.date >= dated[NEWEST - 1]}
    return said.pop() if len(said) == 1 else None


def _agree(
    from_reviews: Counter[Aircon], from_photos: Counter[Aircon], answers: set[Aircon]
) -> bool:
    """Whether 80% of all the evidence, and at least half of each source's, is in `answers`.

    The second part stops many reviews drowning out a few photos that say otherwise, or the
    reverse.
    """
    sources = [source for source in (from_reviews, from_photos) if source.total()]
    matching = [sum(source[answer] for answer in answers) for source in sources]
    total = sum(source.total() for source in sources)
    return sum(matching) * 100 >= AGREEMENT_PERCENT * total and all(
        count * 2 >= source.total() for count, source in zip(matching, sources, strict=True)
    )
