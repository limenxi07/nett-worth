"""Seam 6: Apify's answers in, fetched reviews out. All rows are invented."""

from io import BytesIO
from typing import Any

import pytest

from nettworth import apify
from nettworth.apify import Apify, ApifyError


def row(review_id: str = "r1", **changes: Any) -> dict[str, Any]:
    """One review in the shape kaix/google-maps-reviews-scraper returned in December 2026."""
    return {
        "place": {"placeId": "place-1", "name": "Test Noodles"},
        "reviewId": review_id,
        "url": "https://example.com/REVIEW-LINK",
        "publishedAt": "2026-12-20T06:00:00.000Z",
        "lastEditedAt": None,
        "text": "Laksa too salty",
        "textTranslated": None,
        "originalLanguage": None,
        "rating": 2,
        "author": {"name": "REVIEWER-NAME", "url": "https://example.com/PROFILE-LINK"},
        "photos": [],
        "ownerResponse": None,
        **changes,
    }


def photo(photo_id: str, **changes: Any) -> dict[str, Any]:
    return {
        "id": photo_id,
        "url": f"https://photos.example.com/{photo_id}=k-no",
        "uploadedAt": "2026-12-19T06:00:00.000Z",
        "video": None,
        **changes,
    }


class FakeApi:
    """Stands in for api.apify.com."""

    def __init__(self, *rows: dict[str, Any], status: str = "SUCCEEDED") -> None:
        self.rows, self.status = list(rows), status
        self.started: list[tuple[str, dict[str, Any]]] = []

    def __call__(self, path: str, body: dict[str, Any] | None = None) -> Any:
        if body is not None:
            self.started.append((path, body))
        if path.startswith("users/me/limits"):
            return {"data": {"current": {"monthlyUsageUsd": 1.25}}}
        if path.startswith("datasets/"):
            return self.rows
        run = {"id": "run", "status": self.status, "defaultDatasetId": "d", "usageTotalUsd": 0.07}
        return {"data": run}


def fetch(api: FakeApi, places: tuple[str, ...] = ("place-1",)) -> Any:
    return Apify(api, settle_s=0).newest_reviews(places, per_place=60, max_usd=2)


def test_reads_stars_text_and_translation() -> None:
    api = FakeApi(row(text="太咸", textTranslated="Too salty", originalLanguage="zh"))
    [review] = fetch(api).reviews
    assert (review.place_id, review.stars, review.date) == ("place-1", 2, "2026-12-20")
    assert (review.text, review.translation, review.language) == ("太咸", "Too salty", "zh")


def test_a_review_without_text_has_empty_text() -> None:
    [review] = fetch(FakeApi(row(text=None))).reviews
    assert (review.text, review.translation, review.photos) == ("", "", ())


def test_reviews_are_newest_first_and_an_edit_counts_as_new() -> None:
    api = FakeApi(
        row("old", publishedAt="2026-01-05T00:00:00.000Z", rating=1),
        row("new", publishedAt="2026-12-01T00:00:00.000Z", rating=2),
        row(
            "edited",
            publishedAt="2025-01-01T00:00:00.000Z",
            lastEditedAt="2026-12-22T00:00:00.000Z",
            rating=3,
        ),
    )
    reviews = fetch(api).reviews
    assert [(r.stars, r.date) for r in reviews] == [
        (3, "2026-12-22"),
        (2, "2026-12-01"),
        (1, "2026-01-05"),
    ]


def test_photos_are_large_enough_to_read_and_videos_are_skipped() -> None:
    photos = [photo("a"), photo("b", uploadedAt=None), photo("c", video={"url": "x"})]
    [review] = fetch(FakeApi(row(photos=photos))).reviews
    assert [(p.date, p.link) for p in review.photos] == [
        ("2026-12-19", "https://photos.example.com/a=s1600"),
        (None, "https://photos.example.com/b=s1600"),
    ]


def test_names_and_links_are_dropped_and_ids_are_hashed_the_same_way_every_time() -> None:
    api = FakeApi(row("GOOGLE-ID", photos=[photo("PHOTO-ID")]))
    [first], [second] = fetch(api).reviews, fetch(api).reviews
    assert first == second
    for private in ("GOOGLE-ID", "REVIEWER-NAME", "PROFILE-LINK", "REVIEW-LINK"):
        assert private not in repr(first)
    assert first.photos[0].photo_id != "PHOTO-ID"


def test_asks_for_the_newest_reviews_and_caps_the_charge() -> None:
    api = FakeApi(row())
    result = fetch(api, ("place-1", "place-2"))
    [(path, request)] = api.started
    assert "maxTotalChargeUsd=2" in path
    assert (request["urls"], request["maxReviews"]) == (["place-1", "place-2"], 60)
    assert request["sort"] == "newest"
    assert result.cost_usd == 0.07


@pytest.mark.parametrize("status", ["FAILED", "ABORTED", "TIMED-OUT"])
def test_an_unfinished_run_is_an_error(status: str) -> None:
    with pytest.raises(ApifyError, match=status):
        fetch(FakeApi(row(), status=status))


def test_a_run_that_finds_nothing_is_an_error() -> None:
    with pytest.raises(ApifyError, match="no reviews"):
        fetch(FakeApi())


def test_reads_what_has_been_spent_this_month() -> None:
    assert Apify(FakeApi()).spent_this_month_usd() == 1.25


def test_dates_are_singapore_dates() -> None:
    late = "2026-12-20T23:00:00.000Z"  # 7 am the next day in Singapore
    [review] = fetch(FakeApi(row(publishedAt=late, photos=[photo("a", uploadedAt=late)]))).reviews
    assert (review.date, review.photos[0].date) == ("2026-12-21", "2026-12-21")


def test_reviews_are_kept_if_the_final_cost_cannot_be_read() -> None:
    class CostUnavailable(FakeApi):
        looked = False

        def __call__(self, path: str, body: dict[str, Any] | None = None) -> Any:
            if path == "actor-runs/run":
                if self.looked:
                    raise ApifyError("Could not reach Apify")
                self.looked = True
            return super().__call__(path, body)

    result = fetch(CostUnavailable(row()))
    assert len(result.reviews) == 1
    assert result.cost_usd == 0.07  # the last figure Apify gave


def test_a_download_cut_off_halfway_counts_as_a_missing_photo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def cut_off(*args: object, **kwargs: object) -> None:
        raise ConnectionResetError

    monkeypatch.setattr(apify, "urlopen", cut_off)
    assert apify.download_photo("https://photos.example.com/a") is None


def test_a_photo_that_is_not_a_jpeg_counts_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    for content, kept in ((b"\xff\xd8 photo", b"\xff\xd8 photo"), (b"<html>Sorry", None)):
        answer = BytesIO(content)
        monkeypatch.setattr(apify, "urlopen", lambda *args, answer=answer, **kwargs: answer)
        assert apify.download_photo("https://photos.example.com/a") == kept


def test_can_ask_only_for_reviews_posted_since_a_date() -> None:
    api = FakeApi(row())
    run_id = Apify(api, settle_s=0).start(["place-1"], per_place=100, max_usd=2, since="2027-01-02")
    assert (run_id, api.started[0][1]["reviewsNewerThan"]) == ("run", "2027-01-02")


def test_a_run_can_be_read_again_without_starting_another() -> None:
    api = FakeApi(row())
    apify_ = Apify(api, settle_s=0)
    run_id = apify_.start(["place-1"], per_place=60, max_usd=2)
    assert apify_.finish(run_id) == apify_.finish(run_id)
    assert len(api.started) == 1


def test_reviews_from_other_sites_or_without_a_date_or_place_are_left_out() -> None:
    others = [
        row("trip", reviewOrigin="Tripadvisor"),
        row("undated", publishedAt=None),
        row("nowhere", place=None),
    ]
    assert len(fetch(FakeApi(row(reviewOrigin="Google"), *others)).reviews) == 1
