"""Asks OneMap, the government's map, for places and train journeys. It needs a free account."""

import json
from collections.abc import Callable
from datetime import date
from http.client import HTTPException
from threading import Lock
from time import sleep
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ONEMAP = "https://www.onemap.gov.sg/api"
SECONDS_APART = 0.25  # between questions. OneMap refuses (error 429) if asked much faster.
_next_question = Lock()

Point = tuple[float, float]  # latitude and longitude
# Takes an address, a body if there is something to send, and the headers. Returns the answer.
Send = Callable[[str, dict[str, str] | None, dict[str, str]], Any]
# Takes the part of the address after "api/", and the question. Returns the answer.
Ask = Callable[[str, dict[str, object]], Any]


class OneMapError(Exception):
    pass


class NoAnswer(OneMapError):
    """OneMap works, but has nothing for this question, such as no train between two places."""


def sign_in(email: str, password: str, send: Send | None = None) -> Ask:
    """Signs in once, at the first question, so a wrong password shows up early."""
    send = send or _send
    token: str | None = None
    signing_in = Lock()  # questions may be asked at the same time

    def ask(service: str, question: dict[str, object]) -> Any:
        nonlocal token
        with signing_in:
            if token is None:
                account = {"email": email, "password": password}
                token = send(f"{ONEMAP}/auth/post/getToken", account, {}).get("access_token", "")
            if not token:
                raise OneMapError("OneMap did not accept ONEMAP_EMAIL and ONEMAP_PASSWORD.")
        address = f"{ONEMAP}/{service}?{urlencode(question)}"
        return send(address, None, {"Authorization": token})

    return ask


def search(ask: Ask, words: str) -> list[tuple[dict[str, str], Point]]:
    """What OneMap finds for these words, each with where it is."""
    question = {"searchVal": words, "returnGeom": "Y", "getAddrDetails": "Y", "pageNum": 1}
    answer = ask("common/elastic/search", question)
    if "results" not in answer:
        raise OneMapError(f"OneMap refused the search: {str(answer)[:200]}")
    return [
        (found, (float(found["LATITUDE"]), float(found["LONGITUDE"])))
        for found in answer["results"]
    ]


def train_journeys(ask: Ask, start: Point, end: Point, day: date) -> list[Any]:
    """OneMap's best journeys by train for someone leaving at 12:00, or none if it finds none."""
    return _journeys(ask, start, end, day, "RAIL")


def transit_journeys(ask: Ask, start: Point, end: Point, day: date) -> list[Any]:
    """The same by any public transport, so by bus too."""
    return _journeys(ask, start, end, day, "TRANSIT")


def _journeys(ask: Ask, start: Point, end: Point, day: date, mode: str) -> list[Any]:
    question = {
        "start": f"{start[0]},{start[1]}",
        "end": f"{end[0]},{end[1]}",
        "routeType": "pt",
        "mode": mode,
        "date": f"{day:%m-%d-%Y}",
        "time": "12:00:00",
        "maxWalkDistance": 1000,
        "numItineraries": 3,
    }
    try:
        answer = ask("public/routingsvc/route", question)
    except NoAnswer:
        return []
    if "plan" not in answer:
        raise OneMapError(f"OneMap refused the journey: {str(answer)[:200]}")
    journeys: list[Any] = answer["plan"]["itineraries"]
    return journeys


def walking_seconds(ask: Ask, start: Point, end: Point) -> int:
    question: dict[str, object] = {
        "start": f"{start[0]},{start[1]}",
        "end": f"{end[0]},{end[1]}",
        "routeType": "walk",
    }
    answer = ask("public/routingsvc/route", question)
    if "route_summary" not in answer:
        raise OneMapError(f"OneMap refused the walk: {str(answer)[:200]}")
    return int(answer["route_summary"]["total_time"])


def _send(address: str, body: dict[str, str] | None, headers: dict[str, str]) -> Any:
    data = json.dumps(body).encode() if body else None
    request = Request(address, data, {**headers, "Content-Type": "application/json"})
    with _next_question:
        sleep(SECONDS_APART)
    try:
        with urlopen(request, timeout=30) as answer:
            return json.load(answer)
    except (OSError, HTTPException, ValueError) as error:  # the address never has the password
        if isinstance(error, HTTPError) and error.code == 404:
            raise NoAnswer("OneMap has no answer.") from error
        raise OneMapError(f"Could not use OneMap: {error}") from error
