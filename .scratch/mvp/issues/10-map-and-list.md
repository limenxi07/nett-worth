# 10. Show places on a map and in a list

Status: done
Blocked by: 09
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 9 and 11, 6.1, 6.4, 6.12, 6.14
Needs from owner: Cloudflare account; agree before the first deploy

## What to build

Build the first public version from the trial data: a map, a list and basic details for each place.

## Acceptance criteria

- [x] The map uses MapLibre with OneMap tiles and the required attribution
- [x] The map and list show the same places, and tapping a pin opens that place
- [x] Shows name, place type (Hawker, Restaurant, Bar or Cafe), cuisine, categories, address with unit number where known, and a Google Maps link
- [x] Cuisine is 1 to 3 labels or Unknown, with no fixed list. `cuisines.yaml` merges spellings and adds parent labels, e.g. Teochew also gets Chinese; a new label is accepted and listed for checking. Unit tested
- [x] Categories are any of Coffee, Matcha, Desserts and Drinks, by the three rules in section 6.12. Drinks is shown as "Drinks (alcohol)". Unit tested
- [x] Cuisine and categories use the labels stored in tickets 05 and 08, not raw reviews
- [x] Shows hours for each day, "Open now" or "Closed" in Singapore time, and when hours were last updated; missing hours show "Unknown". Tested, including hours past midnight
- [x] Everything works at 375 px wide without sideways scrolling, tested in Chrome and Safari engines
- [x] One list in the code marks every field in section 6.14 as Shown or Internal. The build fails if public files contain an Internal field or a field not on the list. Tested
- [x] Fields from later slices are left out, not shown as "Unknown"
- [x] Live on Cloudflare Pages

## Comments

**24 December 2026: notes from ticket 08.**

- Reviews' cuisines and categories are in `Topics` in `nettworth/review_topics.py`, for every written review. Keep only counted reviews, as section 6.12 asks. Spellings are not merged yet.

**24 December 2026: slice 0 passed (ticket 09), so this ticket can start.** Ticket 09 stays open only for deleting raw data, which does not block this.

**24 December 2026: built and tested, but not live yet.** Going live needs the owner's Cloudflare account and agreement.

- **Commands:** `make places` writes `app/public/data/places.json` for the 20 trial places, `make build` builds the app, and `make app` runs it. Nothing here uses AI.
- **Trial places:** all 20 have hours, and 11 have a cuisine. The other 9 are Unknown, mostly cafes, a bar and stalls whose cuisine too few reviewers name.
- **Tested:** 16 browser tests at 375 px pass, 8 in each of the Chrome and Safari engines. The build was seen to fail with an Internal field added to the real file.
- **OneMap** needs no key for map tiles. Its terms require the logo and the credit line, which are always visible.
- **Bugs found on the way:** the map first had no height because MapLibre's styles overrode ours, and `.gitignore` would have hidden the app's data file.

Decisions the spec left open, for the owner to confirm:

- **A cuisine from reviews needs 3 reviewers,** the same as categories. Single mentions were often wrong: one review calls Upward Taproom Thai, and one calls Petite Krumbs French.
- **Google's categories count only when they end in "restaurant",** such as "Italian restaurant". "Chinese bakery" gives no cuisine.
- **`id` is public,** though not in section 6.14. It is Google's place ID, which is also in the Google Maps link.
- Places too close to tap share a pin showing how many there are. Tapping it zooms in. Each place has its own link.
- An address keeps out the place's name, which Google repeats inside it, unless the name holds the only unit number.

Not done as the spec says:

- **The menu is not used for cuisine.** Section 6.12 lists it as a source, but menu readings store no cuisine. The owner chose to add it in ticket 13, from the stored dish names, which takes one short AI call a place.

Problem with the stored data:

- **Many opening hours are for Christmas week.** Listings were collected on 23 December, and Google shows the coming days, holidays included. Collect them again from 4 January 2027, for which a reminder is set. Details are in ticket 13.

Review: two reviews found gaps in the public file check (file types it skipped, and nested lists), new cuisine labels split by capital letters or never listed, and lost unit numbers. All fixed, with tests. Places at exactly the same spot cannot be tapped apart; no trial place is affected, and it is noted in ticket 13.

**24 December 2026: live at https://nett-worth.pages.dev. Ticket done.** The owner agreed to the deploy.

- `make deploy` builds the app, checks it and uploads it to Cloudflare Pages from the owner's Mac. Nothing deploys by itself when `main` changes.
- **Cloudflare now steers new static sites to Workers.** Without `--force`, `wrangler pages project create` set up a Worker that would have uploaded the whole `app` source folder. The sign-in had no access to Workers, so nothing was uploaded. The project now exists, so `--force` is not needed again.
- **Checked live** with OneMap's real tiles in both engines at 375 px, and the live data file matches this repository.
- Just after the first deploy, the map's pins did not appear in one of two browsers. Three later runs worked, and the cause was not found. If the map's code cannot load, the list now still works. Tested.
- **Cuisine order, decided by the owner:** Google's categories, the place's name, the menu, then reviews if at least 3 reviewers agree. To be built in ticket 13.
