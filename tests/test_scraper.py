"""Seam 3: run a scraper, and stop with a clear error when something is wrong.

A small shell script stands in for gosom, so nothing here touches the internet.
"""

import time
from pathlib import Path

import pytest

from nettworth.scraper import ScrapeError, run

FINISHED = '{"level":"info","status":"success","message":"job finished"}'


def fake_scraper(tmp_path: Path, *script: str) -> list[str]:
    path = tmp_path / "fake.sh"
    path.write_text("\n".join(script))
    return ["sh", str(path)]


def test_a_successful_run_returns_quietly(tmp_path: Path) -> None:
    output = tmp_path / "out.jsonl"
    run(fake_scraper(tmp_path, f"echo '{FINISHED}'", f"echo '{{}}' > {output}"), output)


@pytest.mark.parametrize(
    "line",
    [
        "Our systems have detected unusual traffic from your computer network",
        "navigated to https://www.google.com/sorry/index?continue=maps",
        '{"level":"error","error":"status code 429","status":"failed","message":"job finished"}',
    ],
)
def test_a_block_stops_the_run_at_once(tmp_path: Path, line: str) -> None:
    output = tmp_path / "out.jsonl"
    command = fake_scraper(tmp_path, f"echo '{line}'", "exec sleep 30")
    started = time.monotonic()
    with pytest.raises(ScrapeError, match="Google blocked the scraper"):
        run(command, output)
    assert time.monotonic() - started < 5


def test_a_crash_is_reported_with_the_last_message(tmp_path: Path) -> None:
    command = fake_scraper(tmp_path, "echo 'could not start the browser'", "exit 3")
    with pytest.raises(ScrapeError, match="could not start the browser"):
        run(command, tmp_path / "out.jsonl")


def test_finding_nothing_is_an_error(tmp_path: Path) -> None:
    output = tmp_path / "out.jsonl"
    with pytest.raises(ScrapeError, match="no places"):
        run(fake_scraper(tmp_path, f": > {output}"), output)


def test_a_run_where_most_pages_failed_is_an_error(tmp_path: Path) -> None:
    output = tmp_path / "out.jsonl"
    failed = '{"level":"error","error":"timeout","status":"failed","message":"job finished"}'
    script = [f"echo '{FINISHED}'", f"echo '{failed}'", f"echo '{failed}'", f"echo '{{}}' > {output}"]
    with pytest.raises(ScrapeError, match="2 of 3 pages failed"):
        run(fake_scraper(tmp_path, *script), output)
