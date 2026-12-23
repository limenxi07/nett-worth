# 09. Slice 0 report and go/no-go decision

Status: ready-for-agent
Blocked by: 03, 04, 05, 06, 07, 08
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 4 (slice 0), 6.2, 9
Needs from owner: Owner makes the decision

## What to build

Bring the trial results into one report so the owner can decide whether to start slice 1. No interface work starts before this passes.

## Acceptance criteria

- [ ] Shows every check in the slice 0 table with its real result and pass or fail
- [ ] Projects Apify and AI cost for 200 places from actual trial costs
- [ ] Records how many of the 20 places have popular times
- [ ] Marks each "Unverified" item in section 9 as confirmed, false or still open
- [ ] For any failed check, applies or proposes the fallback in the table
- [ ] Raw trial text and photos are deleted once the trial is complete
- [ ] The owner's decision is written under `## Comments`
