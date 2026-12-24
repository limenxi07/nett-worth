"""Fetches reviews through Apify, and is the only code that knows Apify's formats.

The scraper reads public pages and is never signed in to Google. It returns reviewer names
and profile links, so only the fields named in `_parse` are copied out of its answer.
"""

import json
import time
from collections.abc import Callable, Sequence
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from nettworth.reviews import Fetched, Photo, Review

SCRAPER = "kaix~google-maps-reviews-scraper"
# A 20-review test on 23 December 2026 cost $0.000056 a review. This leaves some room.
ESTIMATED_USD_PER_REVIEW = 0.0001
PHOTO_SIZE = "s1600"  # longest side in pixels. The default is too small to read a menu.
SINGAPORE = ZoneInfo("Asia/Singapore")
STILL_GOING = ("READY", "RUNNING", "TIMING-OUT", "ABORTING")

# Takes a path and, to start something, a body. Returns the decoded JSON answer.
Api = Callable[..., Any]


class ApifyError(Exception):
    pass


class RunFailed(ApifyError):
    """Apify's run ended without finishing, so waiting for it again is no use."""


class Apify:
    def __init__(self, api: Api, settle_s: float = 5) -> None:
        self._api = api
        self._settle_s = settle_s

    def spent_this_month_usd(self) -> float:
        return float(self._api("users/me/limits")["data"]["current"]["monthlyUsageUsd"])

    def newest_reviews(self, place_ids: Sequence[str], per_place: int, max_usd: float) -> Fetched:
        """Fetch the newest reviews of each place. Apify itself stops the run at `max_usd`."""
        fetched = self.finish(self.start(place_ids, per_place, max_usd))
        if not fetched.reviews:
            raise ApifyError("Apify found no reviews. Google may be blocking it.")
        return fetched

    def start(
        self, place_ids: Sequence[str], per_place: int, max_usd: float, since: str | None = None
    ) -> str:
        """Start a run and return its ID. Money is spent from here on.

        With `since`, a date, only reviews first posted on or after it are fetched.
        """
        request = {
            "urls": list(place_ids),
            "maxReviews": per_place,
            "sort": "newest",
            "language": "en",
            "region": "SG",
        }
        if since:
            request["reviewsNewerThan"] = since
        run = self._api(f"acts/{SCRAPER}/runs?maxTotalChargeUsd={max_usd}", request)["data"]
        return str(run["id"])

    def finish(self, run_id: str) -> Fetched:
        """Wait for a run and return its reviews. Doing this again for the same run is free."""
        run_path = f"actor-runs/{run_id}"
        run = self._api(run_path)["data"]
        while run["status"] in STILL_GOING:
            run = self._api(f"{run_path}?waitForFinish=30")["data"]
        if run["status"] != "SUCCEEDED":
            raise RunFailed(f"The Apify run ended as {run['status']}, so nothing was saved.")

        rows = self._api(f"datasets/{run['defaultDatasetId']}/items")
        time.sleep(self._settle_s)  # the final cost appears a few seconds after the run ends
        try:
            run = self._api(run_path)["data"]
        except ApifyError:
            pass  # keep the last figure, rather than lose reviews already paid for
        cost = float(run["usageTotalUsd"])
        newest_first = sorted(filter(_is_usable, rows), key=_updated_at, reverse=True)
        return Fetched([_parse(row) for row in newest_first], cost)


def connect(token: str) -> Api:
    """The real Apify API. The token goes in a header, so it never appears in a link or error."""

    def call(path: str, body: dict[str, Any] | None = None) -> Any:
        request = Request(
            f"https://api.apify.com/v2/{path}",
            data=None if body is None else json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=90) as answer:
                return json.load(answer)
        except HTTPError as error:
            raise ApifyError(f"Apify refused the request: {error.code} {error.reason}") from error
        except (OSError, HTTPException) as error:
            raise ApifyError(f"Could not reach Apify: {error}") from error

    return call


def download_photo(link: str) -> bytes | None:
    """The photo, or None if it is no longer there or not a JPEG, which is what the AI is told."""
    try:
        with urlopen(link, timeout=30) as answer:
            photo = bytes(answer.read())
    except (OSError, HTTPException):
        return None
    return photo if photo.startswith(b"\xff\xd8") else None


def _is_usable(row: dict[str, Any]) -> bool:
    """Google shows hotels' reviews from sites such as Tripadvisor too, which may have no date."""
    from_google = row.get("reviewOrigin") in (None, "Google")
    return bool(from_google and row["place"] and row["publishedAt"])


def _updated_at(row: dict[str, Any]) -> str:
    return str(row["lastEditedAt"] or row["publishedAt"])


def _parse(row: dict[str, Any]) -> Review:
    return Review(
        review_id=_hash(row["reviewId"]),
        place_id=row["place"]["placeId"],
        date=_singapore_date(_updated_at(row)),
        stars=row["rating"],
        text=row["text"] or "",
        translation=row["textTranslated"] or "",
        language=row["originalLanguage"],
        photos=tuple(
            Photo(
                photo_id=_hash(photo["id"]),
                date=_singapore_date(photo["uploadedAt"]) if photo["uploadedAt"] else None,
                link=f"{photo['url'].rsplit('=', 1)[0]}={PHOTO_SIZE}",
            )
            for photo in row["photos"]
            if not photo["video"]
        ),
    )


def _singapore_date(utc_time: str) -> str:
    return datetime.fromisoformat(utc_time).astimezone(SINGAPORE).date().isoformat()


def _hash(google_id: str) -> str:
    """Recognises the same review next time without keeping Google's ID, which links to it."""
    return sha256(google_id.encode()).hexdigest()
