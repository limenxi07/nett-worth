"""`make aircon-test-places`: collect the newest reviews and photos of the 20 aircon test places."""

import os
import sys
from pathlib import Path

import yaml

from nettworth.apify import Apify, ApifyError, connect, download_photo
from nettworth.collect_reviews import OverBudget, collect_reviews
from nettworth.eval_aircon import load_places
from nettworth.raw import RAW
from nettworth.reviews import ReviewStore

ROOT = Path(__file__).parent.parent
AIRCON_TEST = RAW / "aircon_test"  # apart from the trial places, and deleted with other raw files


def main() -> None:
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        sys.exit("Add APIFY_TOKEN to .env first.")
    try:
        collect_reviews(
            {place.place_id: place.name for place in load_places(ROOT / "eval/aircon/places.yaml")},
            Apify(connect(token)),
            download_photo,
            ReviewStore(AIRCON_TEST / "records.sqlite"),  # not the app's, as these are not places
            AIRCON_TEST,
            yaml.safe_load((ROOT / "limits.yaml").read_text())["apify_usd_per_month"],
        )
    except (ApifyError, OverBudget) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
