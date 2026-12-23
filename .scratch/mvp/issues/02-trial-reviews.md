# 02. Collect reviews for the trial places

Status: ready-for-agent
Blocked by: 01
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 6.2, 6.4
Needs from owner: Apify account and token in `.env`

## What to build

Fetch the newest 60 reviews and up to 15 photos for each trial place through an Apify scraper, behind its own module so it can be replaced.

Raw text and photos are needed by tickets 03, 05, 06, 07, 08 and 25. Keep them in a git-ignored folder until the trial run completes, and for 7 days at most. If they expire first, collect the trial set again (about 1,200 reviews, roughly US$0.42 at the assumed rate).

## Acceptance criteria

- [x] Prints the estimated cost before spending, and stops if it is over the configured limit (default US$5 a month)
- [x] Reviews arrive newest first, with dates, stars, text and photos where present
- [x] SQLite holds one record per review with a hashed ID, date, stars and whether it had text; no text, reviewer name or profile link
- [x] SQLite holds one record per photo with a hashed ID, place and date; no photo or link. Later tickets add labels to it, so evidence survives when photos are deleted
- [ ] Raw files older than 7 days are deleted automatically, and one command deletes them on demand. Tested
- [x] Running it again does not duplicate reviews
- [x] Prints reviews collected per place and the actual cost per 1,000 reviews

## Comments

**23 December 2026: built and run for real. One criterion is waiting for the owner.** 1,200 reviews (60 for each of the 20 places) and 295 photos, for US$0.055, or US$0.05 per 1,000 reviews. A run takes about 50 seconds. A second run added no duplicates.

- **Open: the 7-day limit.** Files over 7 days old are deleted whenever `make reviews`, `make listings` or `make trial` runs, and `make clean-raw` deletes them all at once. Both are tested. If no command runs, nothing is deleted, so files can outlast 7 days. The owner needs to accept this or ask for a daily job on the Mac.
- **Scraper:** `kaix/google-maps-reviews-scraper`. In a 20-review test it matched `web_wanderer/google-reviews-scraper` (US$0.45 per 1,000), and it also gives exact times and photo upload dates. The most used one, by `compass`, costs US$0.60 per 1,000, so 200 places would go over the US$5 limit. At this rate 200 places cost about US$0.55.
- Between 28 and 56 of each place's 60 reviews have text. Lin Da Ma has 28, so it is the most likely to miss the 20 counted reviews.
- An edited review is dated by its last edit, because Google orders reviews that way. Dates are Singapore dates.
- Photos are fetched at up to 1,600 pixels. The default of 512 is too small to read a menu.
- The run asks Apify to stop at whatever is left of the monthly limit. Whether Apify enforces that for this scraper has not been tested. The free plan has its own US$5 cap.
- If the connection drops during a run, its reviews are not saved and running it again costs about US$0.06. Resuming belongs to ticket 13.
- The raw files expire on 30 December 2026. Tickets 03, 05, 06, 07, 08 and 25 need them, or a new collection.
