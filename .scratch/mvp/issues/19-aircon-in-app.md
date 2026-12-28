# 19. Show and filter by aircon

Status: done
Blocked by: 08, 13, 18
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 6 and 10
Needs from owner: None

## What to build

Show the aircon answers that `make refresh` (ticket 13) already stores. Nothing is labelled here, because the raw reviews and photos are gone.

## Acceptance criteria

- [x] Shows Yes, No, Partial or Unknown with the evidence count, e.g. "3 reviews, 2 photos"
- [x] The aircon filter works with the others and reports hidden unknowns
- [x] Uses stored labels only, with no new scraping or AI cost
- [x] Shows when the aircon answer was last updated
- [x] Reports the share of places with an answer other than Unknown, against the 60% success measure

## Comments

**24 December 2026: notes from ticket 08.**

- `LabelStore.answer` gives the answer and evidence count. The date it was worked out is in the `updated` column of `place_aircon`, which `answer` does not return yet.
- A stall's answer comes from its hawker centre, and some places' from their mall, so they can have 0 reviews and 0 photos. Show the source instead, or "0 reviews, 0 photos" will look wrong.

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**24 December 2026: notes from ticket 28.** Once aircon is shown, ask the owner whether `make review` should list places whose aircon is Unknown. That means a new `Kind` in `nettworth/review_items.py`, its answers in `_changes` in `review_screen.py`, and its heading and buttons in `review_screen.html`.

**24 December 2026: notes from ticket 18.** To add a filter: put it in `Query` and `EVERYTHING` in `app/src/find.ts`, give its answer in `answersTo` (yes, no or "unknown"), and add its control to `Filters.tsx`. The count on the button follows by itself. A browser test, "filters that need later slices are not offered", checks that this filter is absent: change it.

**28 December 2026: built and tested.**

- **Success measure:** 17 of 20 places (85%) have an answer other than Unknown, against the target of 60%. This covers only the 20 trial places, not the full 200, which have not been collected yet. It may be lower then: 8 of the 20 are hawker stalls, which always have an answer because each starts from its centre's. Of the other 12, 9 have one (75%). The answers are 8 No, 6 Partial, 3 Yes and 3 Unknown.
- **Stored labels only:** `make places` read what was in SQLite. No scraping, AI calls or Apify credit. Nothing but aircon changed in `places.json`.
- **On the page:** the answer, then what it is based on, such as "From 3 reviews, 2 photos", then the date. Unknown says "Not clear from reviews or photos", or that they disagree.
- **Usual for the building:** 4 of the 20 have no evidence of their own, all hawker stalls, and say "Usual for its hawker centre". A place says this if its own evidence, judged by the same rules without the centre or mall, gives another answer or none. If it has some evidence, the page adds, for example, "1 photo does not settle it". The field is `aircon.source`.
- **A corrected answer drops the evidence count,** because those reviews and photos do not support it. `Yes` and `No` can be typed in `overrides.yaml` without quotes.
- **`make places` now names any place whose aircon was never worked out,** as it does for menus and dishes. Unknown after looking is not named.

- **The filter offers Yes and No, and Yes finds Partial places too.** The owner decided this on 28 December 2026. The first version had Partial as a choice of its own. The place's page still says Partial.
- **The list does not show aircon,** only the place's page. The spec does not ask for more.

Surprise: the build's privacy check refuses any field named `photos`, so the counts are `aircon.review_count` and `aircon.photo_count`, not the names listed earlier. The check was not loosened.

Review: two reviews found the same three faults, all fixed. The page called evidence "not enough" when it was enough but disagreed. A place outside any mall could be called "Usual for its mall" if `make labels` stopped halfway and `make places` ran next. And an answer the owner corrected to Unknown said that no review or photo mentions aircon, when some did.

Known limit: where an answer came from is worked out again at `make places`, not stored. If the aircon rules in `nettworth/aircon.py` change, run `make labels` before `make places`, or a place's source could be wrong. `make refresh` always does both.

**28 December 2026: `make review` lists places whose aircon is Unknown,** as the owner asked. This settles the note from ticket 28.

- 3 of the 20 are listed now: Fortuna, Bar-Roque Grill and Shukuu. The buttons are Yes, No and Partial. The full run will add more.
- An answer goes in `overrides.yaml` with its date, which the app then shows as the date aircon was last updated. The page shows no evidence count for it.
- It is asked again only if reviews and photos later give an answer. The owner's answer applies until they change it.
- There is no "leave it Unknown" button. Skip lasts until the page is reloaded, so a place the owner does not know stays on the list.
