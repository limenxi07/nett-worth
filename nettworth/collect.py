"""`make listings`: collect listings, then choose the places and the 20 trial places."""

import argparse
import shutil
import sys
from pathlib import Path

import yaml

from nettworth.areas import load_areas
from nettworth.scraper import ScrapeError, scrape_area, scrape_stalls
from nettworth.selection import Candidate, find_candidates, pick_places, pick_trial_places
from nettworth.store import ListingStore

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw" / "listings"
TRIAL_FILE = ROOT / "trial_places.yaml"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stored", action="store_true", help="use stored listings, do not scrape")
    args = parser.parse_args()

    areas = load_areas(ROOT / "areas.yaml")
    store = ListingStore(DATA / "nettworth.sqlite")
    if not args.stored:
        print("Collecting listings. This takes several minutes.", flush=True)
        try:
            store.replace_from([scrape_stalls(areas, RAW), scrape_area(areas, RAW)])
        except ScrapeError as error:
            sys.exit(str(error))
        shutil.rmtree(RAW)  # raw rows include reviewer names

    listings = store.all()
    candidates = find_candidates(listings, areas)
    places = pick_places(candidates)
    print(f"\n{len(listings)} listings stored")
    print(f"{len(candidates)} candidates qualify ({_split(candidates)})")
    print(f"{len(places)} places picked ({_split(places)})")
    if not TRIAL_FILE.exists():
        _save_trial(pick_trial_places(places))
    print(f"\nTrial places, fixed in {TRIAL_FILE.name}:")
    for number, trial in enumerate(yaml.safe_load(TRIAL_FILE.read_text()), start=1):
        print(f"{number:>3}. {trial['name']} | {trial['hawker_centre'] or '-'}")


def _save_trial(trial: list[Candidate]) -> None:
    """Fix the trial places, so a later scrape cannot swap them halfway through the trial."""
    rows = [
        {"place_id": p.listing.place_id, "name": p.listing.name, "hawker_centre": p.hawker_centre}
        for p in trial
    ]
    TRIAL_FILE.write_text(yaml.safe_dump(rows, allow_unicode=True, sort_keys=False))


def _split(places: list[Candidate]) -> str:
    stalls = sum(place.hawker_centre is not None for place in places)
    return f"{stalls} hawker stalls, {len(places) - stalls} others"


if __name__ == "__main__":
    main()
