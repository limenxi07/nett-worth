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

- [ ] Prints the estimated cost before spending, and stops if it is over the configured limit (default US$5 a month)
- [ ] Reviews arrive newest first, with dates, stars, text and photos where present
- [ ] SQLite holds one record per review with a hashed ID, date, stars and whether it had text; no text, reviewer name or profile link
- [ ] SQLite holds one record per photo with a hashed ID, place and date; no photo or link. Later tickets add labels to it, so evidence survives when photos are deleted
- [ ] Raw files older than 7 days are deleted automatically, and one command deletes them on demand. Tested
- [ ] Running it again does not duplicate reviews
- [ ] Prints reviews collected per place and the actual cost per 1,000 reviews
