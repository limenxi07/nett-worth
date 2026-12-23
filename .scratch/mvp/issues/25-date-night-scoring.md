# 25. Score places for date night and evaluate it

Status: ready-for-agent
Blocked by: 02, 04, 05
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 15, 6.13, 8.1
Needs from owner: OK for the cost of collecting photos of the 20 test places

## What to build

Score photos of each place, apply the date night rules and evaluate them. This is built in slice 0 because photos are deleted after each run; the tag appears in the app in ticket 26. Explain the evaluation as it is written, since the owner must be able to explain it.

## Acceptance criteria

- [ ] Uses only photos that show the place itself, not close-ups of food or menus
- [ ] The AI scores each usable photo from 1 to 5 on lighting, decor, comfort and spacing of seating, and tidiness, and is told to ignore the people in it
- [ ] A place gets the tag if its average across all four and all photos is 4.0 or more. Unit tested at the boundary
- [ ] Fewer than 3 usable photos gives no tag, stored as "not assessed". Unit tested
- [ ] Hawker places are not assessed. Unit tested
- [ ] Photo scores and the place's score are stored as internal
- [ ] The evaluation uses 10 restaurants from published lists of romantic restaurants in Singapore, with the lists recorded, and 10 fast-food or food-court outlets. It judges photos only and skips the Hawker rule, so food-court outlets are scored
- [ ] The 20 test places are fixed before any prompt tuning and are not trial places. Prompts are tuned on the trial places, and the test places are used only for the final score
- [ ] The report scores assessed places against 80% correct, compares them with a simple non-AI baseline, and shows how many could not be assessed
- [ ] The report says date night is a matter of taste and that the test compares clear extremes
- [ ] A failed evaluation is reported as failed and does not block slice 1
- [ ] No photo is committed

## Comments

**23 December 2026: notes from ticket 03.**

- **`ask` in `nettworth/ai.py` takes text only** until ticket 05 adds photos.
- Expect scores to vary between runs, as ticket 03's labels did. That matters most near the 4.0 pass mark.

**23 December 2026: notes from ticket 04.**

- **Adding a section:** write a class with the parts listed in `nettworth/eval_section.py` and add it to the list in `main` in `nettworth/evaluate.py`. `nettworth/eval_reviews.py` is an example.
- `make eval` gives the final scores. Use `make eval-tuning` while improving a prompt, because it leaves out the examples kept aside.
- All 20 date night test places are for the final score only, so this section makes no calls in a tuning run and needs to say so in its result.
