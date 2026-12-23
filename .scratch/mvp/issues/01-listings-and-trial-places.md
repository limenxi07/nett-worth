# 01. Collect CBD listings and pick the 20 trial places

Status: done
Blocked by: None
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 4, 6.1, 6.2
Needs from owner: Docker installed (or gosom's Mac instructions)

## What to build

Set up the Python project (tests, type checker, Makefile, configuration) and use it for one real job: run the gosom scraper over the area in `areas.yaml`, store listings in SQLite, apply the qualifying rule, and pick 20 trial places. Also add a short `GLOSSARY.md`.

## Acceptance criteria

- [x] `make test` and `make typecheck` run and pass from a fresh clone
- [x] `areas.yaml` defines the 500 m circles around Raffles Place, Telok Ayer and Tanjong Pagar MRT, plus Amoy Street Food Centre, Maxwell Food Centre and Lau Pa Sat
- [x] A place qualifies with at least 100 Google reviews, or 20 for stalls in the three hawker centres; closed businesses are left out. Unit tested
- [x] With more than 200 qualifying, picks 60 hawker stalls and 140 others by review count, and fills from the other group if one is short. Unit tested
- [x] `make listings` prints the candidate count and 20 trial places: 8 hawker stalls and 12 others
- [x] Listings store hours, coordinates, address, price level, photo and menu links, and popular times where present
- [x] Nothing is scraped while signed in to Google, and a block stops the run with a clear message
- [x] `.gitignore` covers SQLite files, raw reviews and photos
- [x] `GLOSSARY.md` defines at least: counted review, Reviews+, nett, typical spend, starting point, trial place
- [x] Install, run, test and type-check commands are added to `CLAUDE.md`

## Comments

**23 December 2026: built and run once for real.** 665 listings, 387 candidates (137 hawker stalls, 250 others), 200 places picked. The scrape took 7.5 minutes and was not blocked.

- **Closed businesses:** first thought not to be reported by gosom. This was wrong; see the next comment.
- **Not returned by gosom, signed out:** popular times (0 of 665), menu links (0) and price level (1). Listing photos were limited to one thumbnail each. The code stores these fields if they ever appear. This affects tickets 05, 09 and 21.
- The trial places are fixed in `trial_places.yaml`, because picking again after a small change replaced most of them. They run evenly from most to least reviewed. No Lau Pa Sat stall was picked.
- Station coordinates come from Wikipedia, checked against Google Maps. OneMap search now needs a token.

**23 December 2026: closed businesses solved, ticket done.** 662 listings, 402 candidates (140 hawker stalls, 262 others), 200 places picked.

- gosom v1.32.0 does report closures: `status` is exactly `CLOSED`. Checked on Sky on 57, Tippling Club and Restaurant ANDRE. The code now reads it. Whether temporarily closed places also give `CLOSED` was not seen, so that is unconfirmed.
- A second scrape found 605 listings and missed 57 of the 387 earlier candidates, which changed 36 of the 200 picks. All 57 were still open when looked up by name. So `make listings` now looks up by name any stored candidate the search missed: open places are kept, closed ones are marked closed, and ones Google no longer has are dropped.
- The search and the lookup were each run for real, but not yet together in one `make listings` run. Tests cover the joined flow. A full run now takes about 12 minutes.
- A first run on an empty database has nothing to look up, so it can still miss places. Running it twice helps.
