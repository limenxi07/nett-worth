# 04. Build `make eval` with the freebie and low-detail test

Status: done
Blocked by: 03
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 8.1
Needs from owner: None

## What to build

Create the evaluation command and its first section: 100 test reviews written to known labels, including traps.

## Acceptance criteria

- [x] 100 labelled test reviews are committed, including traps such as free birthday desserts
- [x] 20% are kept aside, fixed before any prompt tuning, and used only for the final score
- [x] `make eval` writes `eval/report.md` with the score, a simple non-AI baseline and example failures
- [x] The section shows pass or fail against 90% accuracy
- [x] New sections can be added without changing existing ones
- [x] Prints how many AI calls it will make before running, and the estimated cost if they are paid

## Comments

**23 December 2026: notes from ticket 03.**

- **Start here:** `label_batch` in `nettworth/labelling.py` takes a list of English texts and returns their labels, so the evaluation can call it directly. The prompt and the 20-review batch size are in the same file.
- **Answers change between runs.** The same prompt on the same 7 batches gave different answers for a few short reviews. Run the evaluation more than once, or report how much the score varies.
- **Where it goes wrong:** reviews under 5 words, mainly praise of a named drink or dish, named staff, and how staff behaved. Include plenty of these. Obvious ones ("Nice!") were steady.
- **Tried:** making the AI copy out the detail before answering helped with named staff but not with everything. This was 2 runs of 35 or so short reviews, so it is only a hint.
- **Freebies:** no trial review is a real one, so invented examples are the only test. Include event previews and staff asking for a review without offering anything.
- Do not reuse the examples written in the prompt as test reviews, because the AI has been given their answers.

**23 December 2026: built and run for real. Ticket done.** The AI scores 98.3% on the 20 reviews kept aside, against 90% to pass and 70% for the keyword baseline. On the 80 tuning reviews it scores 98.8%, against 83.8%.

- **The prompt was not changed.** The test reviews were committed before the AI saw them, and the first run passed.
- **Variation:** two final runs gave 100% and 98.3%. Each is the average of 3 runs over the same reviews.
- **Main mistake:** "Friendly staff" is usually left out as low-detail, though the prompt counts how staff behaved.
- **Limits:** the reviews are invented and tidier than real ones, and some short tuning reviews are close to the prompt's examples. The report says so.
- **Two commands:** `make eval` gives the final scores. `make eval-tuning` leaves out the reviews kept aside.
- **Cost:** every call uses the Pro plan, so it prints that there is no charge. A paid model would need an estimate added.
- **Open question for the owner:** does a review saying that *other* customers were bribed count as a freebie? Section 6.10 says "the reviewer was given or offered something", but the prompt and one tuning review say yes. The check passes either way.
