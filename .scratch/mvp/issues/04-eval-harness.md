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

## Comments

**23 December 2026: notes from ticket 03.**

- **Start here:** `label_batch` in `nettworth/labelling.py` takes a list of English texts and returns their labels, so the evaluation can call it directly. The prompt and the 20-review batch size are in the same file.
- **Answers change between runs.** The same prompt on the same 7 batches gave different answers for a few short reviews. Run the evaluation more than once, or report how much the score varies.
- **Where it goes wrong:** reviews under 5 words, mainly praise of a named drink or dish, named staff, and how staff behaved. Include plenty of these. Obvious ones ("Nice!") were steady.
- **Tried:** making the AI copy out the detail before answering helped with named staff but not with everything. This was 2 runs of 35 or so short reviews, so it is only a hint.
- **Freebies:** no trial review is a real one, so invented examples are the only test. Include event previews and staff asking for a review without offering anything.
- Do not reuse the examples written in the prompt as test reviews, because the AI has been given their answers.
