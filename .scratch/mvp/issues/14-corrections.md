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
