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
