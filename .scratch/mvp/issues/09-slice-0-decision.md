# 09. Slice 0 report and go/no-go decision

Status: ready-for-agent
Blocked by: 03, 04, 05, 06, 07, 08, 25
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 4 (slice 0), 6.2, 9
Needs from owner: Owner makes the decision

## What to build

Bring the trial results into one report so the owner can decide whether to start slice 1. No interface work starts before this passes.

## Acceptance criteria

- [ ] Shows every check in the slice 0 table with its real result and pass or fail
- [ ] Shows the date-night evaluation as its own check. If it fails, slice 1 can still start and the tag is held back until it passes
- [ ] Projects Apify cost for 200 places from actual trial costs, and AI use both as a share of the Pro plan's limits and at paid API prices
- [ ] Asks the owner which AI to use after the trial
- [ ] Records how many of the 20 places have popular times
- [ ] Marks each "Unverified" item in section 9 as confirmed, false or still open
- [ ] For any failed check, applies or proposes the fallback in the table
- [ ] Every label in section 6.4 is stored for the trial places before raw data is deleted
- [ ] Once the trial is complete, the owner is asked to confirm, and only then are raw trial text and photos deleted with `make clean-raw`
- [ ] The owner's decision is written under `## Comments`
