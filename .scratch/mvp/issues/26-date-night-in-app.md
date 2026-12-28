# 26. Show and filter by date night

Status: ready-for-agent
Blocked by: 13, 18, 25
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 10 and 15, 6.13, 6.14
Needs from owner: None, unless places must be scored again (see below)

## What to build

Show the date night tag that `make refresh` (ticket 13) already stores, and filter by it.

If the evaluation in ticket 25 has not passed, finish this ticket with the tag held back, so slice 4 is not blocked. If it passes only after the prompt or model changes, stored scores are out of date and the photos are gone: estimate the cost of collecting and scoring photos again, and ask the owner first.

## Acceptance criteria

- [ ] The "Date night" tag shows on places that pass, with the note "Judged by AI from photos of the place"
- [ ] Places without the tag show nothing, and neither the app nor its data says a place is unsuitable or not assessed
- [ ] The tag is separate from place type, and no Hawker place has it. Tested
- [ ] The date-night filter works with the others and shows only tagged places. It does not count untagged places as hidden unknowns
- [ ] The score appears nowhere in the app or its data
- [ ] Until the evaluation passes, the tag, its filter and its field are left out. Tested
- [ ] Browser tests cover these at 375 px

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
