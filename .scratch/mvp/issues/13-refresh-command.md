# 13. Refresh all 200 places with one command

Status: ready-for-agent
Blocked by: 09
Slice: 1
Spec: `.scratch/mvp/spec.md`, story 13, 6.2, 6.4, 8.2
Needs from owner: Choose which AI to use, as the Pro plan was agreed for the trial only. Agree the estimated cost before the first full run

## What to build

Join the trial steps into `make refresh` and run it for up to 200 places.

## Acceptance criteria

- [ ] Collects, analyses, validates and builds, then prints places added, changed, closed and failed, plus exclusion tallies
- [ ] Labels everything from reviews and photos in the same run: exclusions, freebies, dishes, menus, cuisine and category mentions, aircon, CDC vouchers, queues and date night. Labels not shown yet are stored in SQLite
- [ ] Raw data is not deleted until every label is stored. Tested
- [ ] New cuisine labels are listed in the summary
- [ ] Prints estimated scraper and AI cost first, and stops if either is over its limit
- [ ] An interrupted run resumes without paying again for finished work. Tested
- [ ] A failed run or failed validation leaves the published data unchanged. Tested
- [ ] Stops if the number of places drops by more than 20%. Tested
- [ ] Later refreshes fetch only newer reviews; leftover credit tops up places with fewer than 50 counted reviews
- [ ] The build fails if public files or the repository contain a review-text, reviewer-name or photo field
- [ ] The build also fails if public files contain an Internal field (the check from ticket 10)
- [ ] Places more than 150 m from their postal code's location, or with a malformed Google Maps link, are hidden
- [ ] Raw data is deleted after a successful run, and after 7 days at most if a run fails. Tested
- [ ] The pipeline test runs on invented data without internet access
- [ ] The live site shows the full set of places

## Comments

**23 December 2026: notes from ticket 03.**

- **Busy places move fast.** Fortuna's newest 60 reviews cover 8 days, while James' Quesadillas' go back to 2022. Fetching a fixed number at each refresh would leave gaps at busy places if refreshes are weeks apart.
- `make ratings` already resumes after a stop and only labels new or edited reviews. Reuse that.
- Labels must be made before raw text is deleted. A review with no label and no text is left out of Reviews+, and the run says how many there are.

**24 December 2026: notes from ticket 06.**

- Restaurants use their website first, so check websites before reading restaurant photos: only promotions are needed from those. `make menus` still reads every photo, which wastes AI calls at 200 places.

**24 December 2026: notes from ticket 07.**

- **Dishes will need a change.** `make dishes` reads all of a place's counted reviews together, so it needs all their text. Once raw text is deleted after each run, a refresh has text only for new reviews, and the place would keep its old dishes. Read the new reviews alone, give the AI the place's existing dish names to reuse, and add to the stored opinions.

**24 December 2026: notes from ticket 08.**

- `label_places` in `nettworth/label_places.py` labels aircon, CDC vouchers, queues, cuisines and categories, and reads only what is new. It needs dates from `ReviewStore`, because the newest evidence counts most.

**24 December 2026: neutral mentions and repeated names (ticket 07).**

- `make dishes` now also joins repeated dish names, which works without review text. That also covers new names from a refresh that mean a dish already stored.

**24 December 2026: notes from ticket 25.**

- `score_places` in `nettworth/score_date_night.py` scores new photos and stores each place's date night answer. It needs each place's type, and makes no AI calls for Hawker places.

**24 December 2026: models are always the latest version (ticket 25).**

- Commands find the exact version with `latest_version` in `nettworth/ai.py`. If a version changes between refreshes, everything whose raw data is still there is read again, so estimate the AI calls before a run. Decide whether a refresh should stop when the version is not the one named in `eval/report.md`.

**24 December 2026: photo scoring for date night was dropped (ticket 25).** Call `tag_places` in `nettworth/tag_date_night.py` instead of `score_places`. It needs no AI, and must run before raw reviews are deleted.
