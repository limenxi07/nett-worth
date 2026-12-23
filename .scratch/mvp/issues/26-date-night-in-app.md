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
