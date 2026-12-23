"""Runs gosom/google-maps-scraper in Docker, and stops if Google blocks it.

The scraper opens Google Maps in a fresh browser that is never signed in. If Google
blocks it, the run ends. It does not retry, switch address or try to get around it.
"""

import subprocess
from pathlib import Path

from nettworth.areas import Areas
from nettworth.listings import Listing

IMAGE = "gosom/google-maps-scraper:v1.32.0"
CONTAINER = "nett-worth-listings"
BLOCK_SIGNS = ("status code 429", "status code 403", "google.com/sorry", "unusual traffic")

AREA_SEARCHES = ("restaurants", "cafes", "bars", "bakeries and desserts")
STALL_SEARCHES = ("hawker stalls in {}", "food stalls in {}", "drinks and dessert stalls in {}")
METRES_PER_DEGREE = 111_000  # close enough this near the equator


class ScrapeError(Exception):
    pass


def scrape_area(areas: Areas, folder: Path) -> Path:
    """Search a grid of points covering every station circle."""
    edges = [(s.lat, s.lon, s.radius_m / METRES_PER_DEGREE) for s in areas.stations]
    south, west = min(lat - r for lat, _, r in edges), min(lon - r for _, lon, r in edges)
    north, east = max(lat + r for lat, _, r in edges), max(lon + r for _, lon, r in edges)
    box = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"
    options = ["-grid-bbox", box, "-grid-cell", "0.5", "-zoom", "17", "-depth", "2"]
    return _scrape("area", AREA_SEARCHES, options, folder)


def scrape_stalls(areas: Areas, folder: Path) -> Path:
    """Search for stalls by the name of each hawker centre."""
    centres = areas.hawker_centres
    searches = tuple(s.format(centre.name) for centre in centres for s in STALL_SEARCHES)
    middle = f"{centres[0].lat},{centres[0].lon}"
    options = ["-geo", middle, "-zoom", "17", "-depth", "10"]
    return _scrape("stalls", searches, options, folder)


def scrape_by_name(listings: list[Listing], folder: Path) -> Path:
    """Look up known places one by one."""
    searches = tuple(f"{listing.name} {listing.postal_code}" for listing in listings)
    middle = f"{listings[0].lat},{listings[0].lon}"
    return _scrape("by_name", searches, ["-geo", middle, "-zoom", "17", "-depth", "1"], folder)


def _scrape(name: str, searches: tuple[str, ...], options: list[str], folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.txt").write_text("\n".join(searches) + "\n")
    output = folder / f"{name}.jsonl"
    output.unlink(missing_ok=True)
    command = [
        *("docker", "run", "--rm", "--name", CONTAINER, "-e", "DISABLE_TELEMETRY=1"),
        *("-v", "nett-worth-playwright:/opt", "-v", f"{folder.resolve()}:/out", IMAGE),
        *("-input", f"/out/{name}.txt", "-json", "-results", f"/out/{name}.jsonl"),
        *("-c", "2", "-exit-on-inactivity", "1m", *options),
    ]
    run(command, output)
    return output


def run(command: list[str], output: Path) -> None:
    """Run a scraper and watch its log. Raises ScrapeError unless it finished properly."""
    succeeded = failed = 0
    last_line = ""
    with subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    ) as process:
        assert process.stdout is not None
        try:
            for line in process.stdout:
                last_line = line.strip() or last_line
                if any(sign in line.lower() for sign in BLOCK_SIGNS):
                    raise ScrapeError(
                        "Google blocked the scraper, so the run stopped. Nothing was saved. "
                        f"Wait before trying again. The scraper said: {last_line[:300]}"
                    )
                succeeded += '"status":"success"' in line
                failed += '"status":"failed"' in line
        except BaseException:  # including Ctrl-C: never leave the scraper running
            process.terminate()
            raise

    if process.returncode != 0:
        raise ScrapeError(f"The scraper crashed. Its last message was: {last_line[:300]}")
    if not output.exists() or output.stat().st_size == 0:
        raise ScrapeError("The scraper found no places. Google may be blocking it quietly.")
    if failed > succeeded:
        raise ScrapeError(f"{failed} of {failed + succeeded} pages failed, so nothing was saved.")
