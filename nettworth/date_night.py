"""The date night rule (spec 6.13): do a place's reviews say it suits a date?

A place gets the tag if at least 2 of its newest 60 reviews call it romantic, or mention a date
night, an anniversary or candlelight. One is not enough, because it may be a family's anniversary
lunch. This needs no AI. Scoring photos of the room with AI was tried and dropped: customers mostly
photograph food, and photos gave no place a tag that its reviews did not.
"""

import re
from enum import StrEnum

REVIEWS_NEEDED = 2
NEWEST_REVIEWS = 60  # so that a place is not tagged for what it was like years ago

WORDS = re.compile(r"\b(romantic|date night|anniversary|candlelit)\b")
NOT_WORDS = {"not", "no", "never", "hardly", "isn't", "wasn't", "isn’t", "wasn’t"}


class DateNight(StrEnum):
    YES = "Date night"
    NO = "No tag"
    NOT_ASSESSED = "Not assessed"  # Hawker places


def decide_date_night(reviews: int) -> DateNight:
    """`reviews` is how many of the newest reviews suggest a date night."""
    return DateNight.YES if reviews >= REVIEWS_NEEDED else DateNight.NO


def suggests_date_night(review: str) -> bool:
    """Whether a review uses one of the words, without "not" or similar up to 3 words before it."""
    text = review.lower()
    return any(
        not NOT_WORDS & set(re.split(r"[.!?]", text[: found.start()])[-1].split()[-3:])
        for found in WORDS.finditer(text)
    )
