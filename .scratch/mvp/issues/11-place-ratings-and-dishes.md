# 11. Show Reviews+ and dishes on the place page

Status: ready-for-agent
Blocked by: 10
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 2 and 3
Needs from owner: None

## What to build

Add the stricter rating and dish lists to each place.

## Acceptance criteria

- [ ] Shows Reviews+ to one decimal place with the count and date range, or "Not enough data"
- [ ] Shows "Freebies for reviews" where it applies, with no count
- [ ] Exclusion tallies appear nowhere in the app or its data
- [ ] A short "How Reviews+ works" note explains which reviews are left out, and that a dish needs at least 3 reviewers to be listed
- [ ] Shows "Order this" and "Maybe skip" as dish names only, or "Not enough dish mentions"
- [ ] Dish mention counts appear nowhere in the app or its data
- [ ] Shows when the ratings were last updated
- [ ] Browser tests cover these at 375 px

## Comments

**24 December 2026: notes from ticket 07.**

- `choose_dishes` in `nettworth/dishes.py` gives the names to show. Both lists empty means "Not enough dish mentions". Show nothing for one empty list.
- `make dishes` also says "Unknown" for a place whose reviews were never labelled or read.

**24 December 2026: neutral mentions and repeated names (ticket 07).**

- Before `choose_dishes`, pass a place's opinions through `rename` with `DishStore.names`, as `find_dishes` does. Otherwise repeated dishes come back.
- The "How Reviews+ works" note should say that a dish needs at least 3 reviewers with a clear opinion.

**24 December 2026: notes from ticket 10.**

- Add fields in `publish` in `nettworth/publish.py`, using the names listed in `nettworth/public_fields.py`, and to `Place` in `app/src/places.ts`. The build fails for any name not on that list.
- Remove these words from the browser test "details from later slices are left out" as they start to appear.
