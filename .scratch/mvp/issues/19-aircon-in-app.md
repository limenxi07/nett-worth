# 19. Show and filter by aircon

Status: ready-for-agent
Blocked by: 08, 13, 18
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 6 and 10
Needs from owner: None

## What to build

Show the aircon answers that `make refresh` (ticket 13) already stores. Nothing is labelled here, because the raw reviews and photos are gone.

## Acceptance criteria

- [ ] Shows Yes, No, Partial or Unknown with the evidence count, e.g. "3 reviews, 2 photos"
- [ ] The aircon filter works with the others and reports hidden unknowns
- [ ] Uses stored labels only, with no new scraping or AI cost
- [ ] Shows when the aircon answer was last updated
- [ ] Reports the share of places with an answer other than Unknown, against the 60% success measure

## Comments

**24 December 2026: notes from ticket 08.**

- `LabelStore.answer` gives the answer and evidence count. The date it was worked out is in the `updated` column of `place_aircon`, which `answer` does not return yet.
- A stall's answer comes from its hawker centre, and some places' from their mall, so they can have 0 reviews and 0 photos. Show the source instead, or "0 reviews, 0 photos" will look wrong.

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**24 December 2026: notes from ticket 28.** Once aircon is shown, ask the owner whether `make review` should list places whose aircon is Unknown. That means a new `Kind` in `nettworth/review_items.py`, its answers in `_changes` in `review_screen.py`, and its heading and buttons in `review_screen.html`.

**24 December 2026: notes from ticket 18.** To add a filter: put it in `Query` and `EVERYTHING` in `app/src/find.ts`, give its answer in `answersTo` (yes, no or "unknown"), and add its control to `Filters.tsx`. The count on the button follows by itself. A browser test, "filters that need later slices are not offered", checks that this filter is absent: change it.
