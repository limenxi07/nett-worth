# 04. Build `make eval` with the freebie and low-detail test

Status: ready-for-agent
Blocked by: 03
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 8.1
Needs from owner: None

## What to build

Create the evaluation command and its first section: 100 test reviews written to known labels, including traps.

## Acceptance criteria

- [ ] 100 labelled test reviews are committed, including traps such as free birthday desserts
- [ ] 20% are kept aside, fixed before any prompt tuning, and used only for the final score
- [ ] `make eval` writes `eval/report.md` with the score, a simple non-AI baseline and example failures
- [ ] The section shows pass or fail against 90% accuracy
- [ ] New sections can be added without changing existing ones
- [ ] Prints how many AI calls it will make before running, and the estimated cost if they are paid
