# 14. Correct mistakes and report errors

Status: ready-for-agent
Blocked by: 11, 13
Slice: 1
Spec: `.scratch/mvp/spec.md`, story 14
Needs from owner: Owner chooses where error reports go

## What to build

Let the owner override any field, and let visitors report errors.

## Acceptance criteria

- [x] An entry in `overrides.yaml` can change any field of a place or hide the place
- [x] Overrides survive a refresh. Tested
- [x] An override for an unknown place or field fails with a clear message
- [ ] Every place page has a working "Report an error" link that identifies the place

## Comments

**24 December 2026: notes from ticket 13.** `make refresh` publishes the places in `ListingStore.published`, or the trial places before the first refresh. Places it hides are printed with the reason and still have all their labels, so a correction that fixes one needs no new reviews. `why_hidden` in `nettworth/postal_codes.py` decides.

**24 December 2026: cuisines can already be corrected (ticket 13).** `cuisine_review.yaml` holds the owner's cuisines, but lists only places with none. Decide whether `overrides.yaml` should take over its answers, so that a cuisine is never set in two places.

**24 December 2026: ticket 28 builds a review screen on this,** and takes over `cuisine_review.yaml`. So store a correction with the date it was made. Let the charges of a menu be corrected before nett prices are worked out, not only the finished fields.

**24 December 2026: corrections are built. The report link waits for the owner's form.**

*Results*

- `overrides.yaml` can change every field the app shows now, except the place's ID, and can hide or show a place. Its header explains how to use it.
- With no corrections, `make places` on the trial's data writes exactly the same file as before. On that data, "Nett on menu" at Bar-Roque Grill took its first dish from $23.98 est. to $20.00 and removed "est." from its spend. This was only tried, not kept.
- Refreshes were tested on invented data only, like the rest of `make refresh`.
- **Not done:** the "Report an error" link has a placeholder address, and its browser test fails until a real form's link is in `app/src/ReportError.tsx`. Then check that a report arrives.

*Decisions*

- **Reports go to a Google Form,** chosen by the owner. The repository is private, so visitors could not open an issue on GitHub. The link fills in the place's name and ID, which `overrides.yaml` needs.
- **Charges, dishes and place type are corrected first,** so that nett prices and typical spend follow. A corrected nett price is no longer an estimate.
- **Mistakes stop the command, and leftovers are only listed.** An unknown place or field, an impossible value, a field typed twice, or a cuisine also set in `cuisine_review.yaml` stops it. A correction with nothing left to change, such as a dish no longer on the menu, prints "NEEDS ATTENTION" instead, so that a finished refresh is not lost.
- **`make refresh` checks the file before it spends anything.** If Google gives a place a new ID during a run, its corrections stop the run at the end. Change the ID and run it again: finished work is kept.
- **`cuisine_review.yaml` stays until ticket 28 replaces it.**

*What the review found, now fixed and tested*

- An impossible date crashed. "None" was published as text. A key typed twice lost the first value.
- The band stayed "est." after every price was corrected. It now looks at the dishes, not at the menu's rule.
- A drink just under $40 dropped out of typical spend once its nett price was corrected.
- Promotions did not follow the menu's new charges if its service charge was not 10%.

*Known limits*

- A dish that the menu lacks cannot be added, and a service charge other than the usual rate cannot be typed. Correct the dishes' nett prices instead.
- A promotion with its own note about charges follows the menu's correction if both had the same charges, because which rule it used is not stored.
- Correcting the place type does not choose again between a website and photos, or judge aircon again.
- Correcting an address does not redo the postal code check. "hide: false" shows the place.
