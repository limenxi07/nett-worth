# 01. Collect CBD listings and pick the 20 trial places

Status: needs-info
Blocked by: None
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 4, 6.1, 6.2
Needs from owner: Docker installed (or gosom's Mac instructions)

## What to build

Set up the Python project (tests, type checker, Makefile, configuration) and use it for one real job: run the gosom scraper over the area in `areas.yaml`, store listings in SQLite, apply the qualifying rule, and pick 20 trial places. Also add a short `GLOSSARY.md`.

## Acceptance criteria

- [x] `make test` and `make typecheck` run and pass from a fresh clone
- [x] `areas.yaml` defines the 500 m circles around Raffles Place, Telok Ayer and Tanjong Pagar MRT, plus Amoy Street Food Centre, Maxwell Food Centre and Lau Pa Sat
- [ ] A place qualifies with at least 100 Google reviews, or 20 for stalls in the three hawker centres; closed businesses are left out. Unit tested
- [x] With more than 200 qualifying, picks 60 hawker stalls and 140 others by review count, and fills from the other group if one is short. Unit tested
- [x] `make listings` prints the candidate count and 20 trial places: 8 hawker stalls and 12 others
- [x] Listings store hours, coordinates, address, price level, photo and menu links, and popular times where present
- [x] Nothing is scraped while signed in to Google, and a block stops the run with a clear message
- [x] `.gitignore` covers SQLite files, raw reviews and photos
- [x] `GLOSSARY.md` defines at least: counted review, Reviews+, nett, typical spend, starting point, trial place
- [x] Install, run, test and type-check commands are added to `CLAUDE.md`

## Comments

**23 December 2026: built and run once for real.** 665 listings, 387 candidates (137 hawker stalls, 250 others), 200 places picked. The scrape took 7.5 minutes and was not blocked.

- **Open: closed businesses.** gosom v1.32.0 does not report "Permanently closed" or "Temporarily closed". Its `status` field holds blurb text such as "Brunch". The code leaves out businesses whose hours say "Closed" on all seven days (1 found), which will miss others. All 20 trial places were checked on Google Maps on this date and none showed a closure notice. Suggested fix: check whether the Apify scraper in ticket 02 reports closures, and use that.
- **Not returned by gosom, signed out:** popular times (0 of 665), menu links (0) and price level (1). Listing photos were limited to one thumbnail each. The code stores these fields if they ever appear. This affects tickets 05, 09 and 21.
- The trial places are fixed in `trial_places.yaml`, because picking again after a small change replaced most of them. They run evenly from most to least reviewed. No Lau Pa Sat stall was picked.
- Station coordinates come from Wikipedia, checked against Google Maps. OneMap search now needs a token.
