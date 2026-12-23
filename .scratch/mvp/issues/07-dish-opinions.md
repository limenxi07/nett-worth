# 07. Find dishes to order and dishes to skip

Status: ready-for-agent
Blocked by: 03, 04
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 3, 8.1
Needs from owner: None

## What to build

Extract dish opinions from counted reviews, apply the order and skip rules, and evaluate against SemEval-2014.

## Acceptance criteria

- [ ] Only counted reviews are used, and a dish needs at least 3 different reviewers
- [ ] "Order this" needs at least 70% positive mentions; "Maybe skip" at least 50% negative. Unit tested at the boundaries
- [ ] Up to 5 dishes in each list, most mentioned first; otherwise "Not enough dish mentions"
- [ ] Positive, neutral and negative mention counts are stored as internal, never as fields to show or publish
- [ ] The SemEval-2014 terms of use are checked and recorded; the dataset is not committed if they forbid it
- [ ] The report scores 80% accuracy and at least 10 points above a keyword baseline
- [ ] The report says the AI may have seen this dataset in training

## Comments

**23 December 2026: notes from ticket 03.**

- 884 reviews count, between 21 and 50 a place. Lin Da Ma has only 21, so it may have no dish with 3 reviewers.
- Use `Review.english` for the text and the stored label to pick counted reviews.
- Keep the dish prompt separate from `INSTRUCTIONS` in `nettworth/labelling.py`. Changing that text makes `make ratings` label all 956 written reviews again.

**23 December 2026: notes from ticket 04.**

- **Adding a section:** write a class with the parts listed in `nettworth/eval_section.py` and add it to the list in `main` in `nettworth/evaluate.py`. `nettworth/eval_reviews.py` is an example.
- `make eval` gives the final scores. Use `make eval-tuning` while improving a prompt, because it leaves out the examples kept aside.
- A result decides its own pass or fail, so it can also require 10 points above the baseline.
