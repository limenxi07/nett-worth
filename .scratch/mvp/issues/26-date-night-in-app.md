# 26. Show and filter by date night

Status: done
Blocked by: 13, 18, 25
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 10 and 15, 6.13, 6.14
Needs from owner: None, unless places must be scored again (see below)

## What to build

Show the date night tag that `make refresh` (ticket 13) already stores, and filter by it.

If the evaluation in ticket 25 has not passed, finish this ticket with the tag held back, so slice 4 is not blocked. If it passes only after the prompt or model changes, stored scores are out of date and the photos are gone: estimate the cost of collecting and scoring photos again, and ask the owner first.

## Acceptance criteria

- [x] The "Date night" tag shows on places that pass, with the note "Based on what reviews say"
- [x] Places without the tag show nothing, and neither the app nor its data says a place is unsuitable or not assessed
- [x] The tag is separate from place type, and no Hawker place has it. Tested
- [x] The date-night filter works with the others and shows only tagged places. It does not count untagged places as hidden unknowns
- [x] How many reviews suggest a date night appears nowhere in the app or its data
- [x] Until the evaluation passes, the tag, its filter and its field are left out. Tested (see "held back" below)
- [x] Browser tests cover these at 375 px

**24 December 2026: notes from ticket 25.**

- The evaluation passed at exactly its pass mark, with only 5 of 20 places assessed. **Ask the owner whether that is enough to show the tag** before building it.
- Few places will have the tag: none of the 20 trial places does. A filter that finds almost nothing may not be worth showing.
- `DateNightStore.answer` gives a place's answer. Show the tag only for `DateNight.YES`, and never the score or "Not assessed".

**24 December 2026: the rule changed (ticket 25).**

- Reviews can now give the tag, so the note is "Judged from reviews, and by AI from photos of the place". This replaces the wording in the first acceptance criterion.
- The evaluation passes, at 12 of 13. One of the 20 trial places has the tag: Shukuu.

**24 December 2026: photo scoring was dropped (ticket 25).** This replaces the notes above where they differ.

- The tag comes from reviews only. Its note is "Based on what reviews say", instead of the wording in the first acceptance criterion.
- The evaluation passes, at 19 of 20, so the tag does not need to be held back. If a rule change is wanted later, no photos have to be collected again.
- `DateNightStore.answer` gives the answer and how many reviews suggest it. The count is internal.

## Comments

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**24 December 2026: notes from ticket 18.** To add a filter: put it in `Query` and `EVERYTHING` in `app/src/find.ts`, give its answer in `answersTo` (yes, no or "unknown"), and add its control to `Filters.tsx`. The count on the button follows by itself. A browser test, "filters that need later slices are not offered", checks that this filter is absent: change it.

**28 December 2026: notes from ticket 19.** `DateNightStore.answer` does not return its date either. `LabelStore.answer` now gives back the answer and the date together. To warn about places nobody has assessed, add them to `nettworth/unknowns.py`. Aircon is in its own section of the place page, `AirconAnswer.tsx`, and in the filters just before Cuisine.

**29 December 2026: built and tested.**

- **Result: 1 of the 20 trial places has the tag: Shukuu**, with 2 reviews, as when ticket 25 ended. Of the others, 11 have no tag and 8 are Hawker places.
- **Held back:** the evaluation passes (19 of 20, `eval/report.md`), so nothing is held back now, and there is no switch for it. Until this ticket, two browser tests checked that the tag and its filter were absent, and `test_every_field_the_app_shows_can_be_corrected` listed the field as not shown yet. This ticket replaced those tests.
- **The criteria changed** to match the later notes above: the note's wording, and "score", which is now the count of reviews.
- **The field:** `date_night` in `places.json` is `true` or `null`, never `false`. `null` does not say if the place has no tag or was not assessed. A test checks that the two files are the same.
- **In the app:** the tag and its note are under the categories, in the list and on the place page. The filter is beside "Open now" and "CDC vouchers". An untagged place is left out, and never counted as hidden because something is unknown.
- **Hawker places** never have the tag, whatever is stored or corrected. `date_night: true` for one is listed as having no effect.
- **Corrections:** `date_night: true` adds the tag, and `false` takes it away. The app then still says "Based on what reviews say", so add it only if reviews support it.
- **Places nobody has assessed:** the app cannot say so, so they are not in `unknowns.py`, which reads the app's data. `make places` prints "Places with no date night answer" instead, with their names. It is 0 now.

**29 December 2026: reviewed, against the spec and against the project's standards.** One bug was found and fixed: a place that Google calls Hawker, but the owner corrected to another type, was never assessed, and nothing said so. `make refresh` and `make date-night` now use the corrected type, and `make places` names such a place until one of them has run.

**Known limits.**

- `nettworth/public_fields.py` checks the names of fields, not their values, so the build would not notice a `false`. The schema in ticket 22 can.
- The CDC voucher list was fetched again, because this ticket's copy of the database did not have it. So all 20 places now say "List checked 29 December 2026". No voucher answer changed: 5 are still "On official list".
