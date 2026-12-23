# 10. Show places on a map and in a list

Status: ready-for-agent
Blocked by: 09
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 9 and 11, 6.1, 6.4, 6.12, 6.14
Needs from owner: Cloudflare account; agree before the first deploy

## What to build

Build the first public version from the trial data: a map, a list and basic details for each place.

## Acceptance criteria

- [ ] The map uses MapLibre with OneMap tiles and the required attribution
- [ ] The map and list show the same places, and tapping a pin opens that place
- [ ] Shows name, place type (Hawker, Restaurant, Bar or Cafe), cuisine, categories, address with unit number where known, and a Google Maps link
- [ ] Cuisine is 1 to 3 labels or Unknown, with no fixed list. `cuisines.yaml` merges spellings and adds parent labels, e.g. Teochew also gets Chinese; a new label is accepted and listed for checking. Unit tested
- [ ] Categories are any of Coffee, Matcha, Desserts and Drinks, by the three rules in section 6.12. Drinks is shown as "Drinks (alcohol)". Unit tested
- [ ] Cuisine and categories use the labels stored in tickets 05 and 08, not raw reviews
- [ ] Shows hours for each day, "Open now" or "Closed" in Singapore time, and when hours were last updated; missing hours show "Unknown". Tested, including hours past midnight
- [ ] Everything works at 375 px wide without sideways scrolling, tested in Chrome and Safari engines
- [ ] One list in the code marks every field in section 6.14 as Shown or Internal. The build fails if public files contain an Internal field or a field not on the list. Tested
- [ ] Fields from later slices are left out, not shown as "Unknown"
- [ ] Live on Cloudflare Pages

## Comments

**24 December 2026: notes from ticket 08.**

- Reviews' cuisines and categories are in `Topics` in `nettworth/review_topics.py`, for every written review. Keep only counted reviews, as section 6.12 asks. Spellings are not merged yet.

**24 December 2026: slice 0 passed (ticket 09), so this ticket can start.** Ticket 09 stays open only for deleting raw data, which does not block this.
