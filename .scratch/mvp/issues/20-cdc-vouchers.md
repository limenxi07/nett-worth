# 20. Show and filter by CDC vouchers

Status: ready-for-agent
Blocked by: 13, 18
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 8 and 10, 6.8
Needs from owner: How to check CDC vouchers separately (see below)

**Remind the owner before starting:** on 24 December 2026 they asked to handle checking for CDC vouchers separately, and to be reminded here. Agree how it should be checked before building.

## What to build

Match places to the official CDC voucher list and use recent reviews as a second source. The review labels are already stored by `make refresh` (ticket 13).

## Acceptance criteria

- [ ] The GoWhere terms are checked and recorded first; if reuse is not allowed, stop and ask the owner
- [ ] Matches need the same postal code and at least 85% name similarity, and the same unit number where both have one. Unit tested
- [ ] Shows "On official list" with the date checked, then "Reviews say yes" or "Reviews say no" with count and latest date, then "Not found on official list"
- [ ] Only reviews from the last 12 months count, and disagreement gives "Not found on official list"
- [ ] Never says "Not accepted" because of a missing match
- [ ] The filter includes "On official list" and "Reviews say yes", each keeping its label
- [ ] The list is updated by `make refresh`

## Comments

**24 December 2026: notes from ticket 08.**

- Only 1 of 956 trial reviews mentions CDC vouchers, so nearly every answer will come from the official list. Labels are in `Topics.vouchers`.

**24 December 2026: notes from ticket 13.** `make refresh` stores the location of each place's postal code in SQLite (`PostalCodeStore` in `nettworth/postal_codes.py`), and labels voucher mentions for all places.

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**24 December 2026: notes from ticket 18.** To add a filter: put it in `Query` and `EVERYTHING` in `app/src/find.ts`, give its answer in `answersTo` (yes, no or "unknown"), and add its control to `Filters.tsx`. The count on the button follows by itself. A browser test, "filters that need later slices are not offered", checks that this filter is absent: change it.

**28 December 2026: notes from ticket 19.** `nettworth/private_fields.py` fails the build if a file in the repository has a field named `photo`, `photos`, `text` or similar. Aircon uses `review_count` and `photo_count`.
