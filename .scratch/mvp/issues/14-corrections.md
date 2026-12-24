# 14. Correct mistakes and report errors

Status: ready-for-agent
Blocked by: 11, 13
Slice: 1
Spec: `.scratch/mvp/spec.md`, story 14
Needs from owner: Owner chooses where error reports go

## What to build

Let the owner override any field, and let visitors report errors.

## Acceptance criteria

- [ ] An entry in `overrides.yaml` can change any field of a place or hide the place
- [ ] Overrides survive a refresh. Tested
- [ ] An override for an unknown place or field fails with a clear message
- [ ] Every place page has a working "Report an error" link that identifies the place

## Comments

**24 December 2026: notes from ticket 13.** `make refresh` publishes the places in `ListingStore.published`, or the trial places before the first refresh. Places it hides are printed with the reason and still have all their labels, so a correction that fixes one needs no new reviews. `why_hidden` in `nettworth/postal_codes.py` decides.

**24 December 2026: cuisines can already be corrected (ticket 13).** `cuisine_review.yaml` holds the owner's cuisines, but lists only places with none. Decide whether `overrides.yaml` should take over its answers, so that a cuisine is never set in two places.

**24 December 2026: ticket 28 builds a review screen on this,** and takes over `cuisine_review.yaml`. So store a correction with the date it was made. Let the charges of a menu be corrected before nett prices are worked out, not only the finished fields.
