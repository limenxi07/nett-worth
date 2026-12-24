"""`make walks`: ask OneMap for the walk to each place from its 2 nearest stations. Uses no AI.

`make refresh` does this itself. This is for the trial places, and after a location is corrected.
"""

import os
import sys
from functools import partial

from nettworth.onemap import OneMapError, sign_in, walking_seconds
from nettworth.overrides import Overrides
from nettworth.publish import OVERRIDES, ROOT, load_trial
from nettworth.station_walks import StationWalkStore, fetch_walks, location, station_platforms
from nettworth.store import ListingStore


def main() -> None:
    database = ROOT / "data" / "nettworth.sqlite"
    listings = ListingStore(database)
    places = listings.published()[0] or load_trial(ROOT / "trial_places.yaml")
    corrections = Overrides(OVERRIDES)
    points = [
        location(one, corrections.changes(one.place_id))
        for one in listings.all()
        if one.place_id in places
    ]
    ask = sign_in(os.environ.get("ONEMAP_EMAIL", ""), os.environ.get("ONEMAP_PASSWORD", ""))
    store = StationWalkStore(database)
    try:
        fetch_walks(points, station_platforms(), partial(walking_seconds, ask), store)
    except OneMapError as error:
        sys.exit(f"{error}\nRun `make walks` again to carry on.")
    found = sum(store.nearest(point) is not None for point in points)
    print(f"{found} of {len(points)} places have their nearest stations. Now run `make places`.")


if __name__ == "__main__":
    main()
