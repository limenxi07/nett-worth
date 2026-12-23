"""`make aircon-test-places` and `make date-night-test-places`: collect the newest reviews and
photos of the 20 places used to test one AI task."""

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import yaml

from nettworth import eval_aircon, eval_date_night
from nettworth.apify import Apify, ApifyError, connect, download_photo
from nettworth.collect_reviews import OverBudget, collect_reviews
from nettworth.raw import RAW
from nettworth.reviews import ReviewStore

ROOT = Path(__file__).parent.parent
# Each is apart from the trial places, and deleted with other raw files.
AIRCON_TEST = RAW / "aircon_test"
DATE_NIGHT_TEST = RAW / "date_night_test"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("test", choices=["aircon", "date-night"])
    if parser.parse_args().test == "aircon":
        folder = AIRCON_TEST
        aircon_places = eval_aircon.load_places(ROOT / "eval/aircon/places.yaml")
        places = {place.place_id: place.name for place in aircon_places}
    else:
        folder = DATE_NIGHT_TEST
        date_night_places = eval_date_night.load_places(ROOT / "eval/date_night/places.yaml")
        places = {place.place_id: place.name for place in date_night_places}

    token = os.environ.get("APIFY_TOKEN")
    if not token:
        sys.exit("Add APIFY_TOKEN to .env first.")
    try:
        collect_reviews(
            places,
            Apify(connect(token)),
            download_photo,
            ReviewStore(folder / "records.sqlite"),  # not the app's, as these are not places
            folder,
            yaml.safe_load((ROOT / "limits.yaml").read_text())["apify_usd_per_month"],
            date.today(),
        )
    except (ApifyError, OverBudget) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
