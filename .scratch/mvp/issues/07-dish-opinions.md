# 07. Find dishes to order and dishes to skip

Status: ready-for-human
Blocked by: 03, 04
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 3, 8.1
Needs from owner: A free META-SHARE account, to download the SemEval-2014 dataset

## What to build

Extract dish opinions from counted reviews, apply the order and skip rules, and evaluate against SemEval-2014.

## Acceptance criteria

- [x] Only counted reviews are used, and a dish needs at least 3 different reviewers
- [x] "Order this" needs at least 70% positive mentions; "Maybe skip" at least 50% negative. Unit tested at the boundaries
- [x] Up to 5 dishes in each list, most mentioned first; otherwise "Not enough dish mentions"
- [x] Positive, neutral and negative mention counts are stored as internal, never as fields to show or publish
- [x] The SemEval-2014 terms of use are checked and recorded; the dataset is not committed if they forbid it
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

**24 December 2026: built and run for real. Not finished: the evaluation has not run, because the dataset needs the owner's account.**

- **To finish:** the owner makes an account at http://metashare.ilsp.gr:8080, accepts the licence and downloads the two sets linked in `HOW_TO_GET_IT` in `nettworth/eval_dishes.py`. The restaurant files go in `data/semeval2014/`. Then run `make eval-tuning`, improve the prompt only if needed, and run `make eval`. Reading the real files is untested: the format was coded from knowledge of it, and tests use invented sentences.
- **Terms of use, checked on the official pages:** licence MS-NC-NoReD, "Academic - Non Commercial Use, No Redistribution". So the dataset is never committed, and the report gives sentence numbers, not sentences. The full licence text could not be opened, only this summary. Unofficial copies exist online, and were not used.
- **`make dishes`:** one call per place with all its counted reviews (up to 50), so the AI can give a dish the same name in all of them. 20 calls take about 3 minutes. SQLite keeps each review's opinion of each dish, and no text.
- **Result: 20 of 20 places have a dish to order or skip.** There was no answer key, but word searches of the raw reviews found few misses: 32 of 32 reviews with "chicken" at Tian Tian, and 10 of 10 with "pizza" at Fortuna.
- **One prompt change:** at first "pizza" was often treated as too general (1 of those 10 reviews), and 4 places had no dish. The prompt now says a type of dish counts.
- **Famous dishes can be missing.** Tian Tian's chicken rice is 45% positive (13 of 29), because many reviews name it without a clear opinion and those count against the 70%. Its only dish is Chili Sauce. This is the spec's rule working as written. The owner may want neutral mentions left out of the share: see ticket 09.
- **Names are not perfectly merged:** "Beer" and "Craft Beer", or "Egg" and "Braised Egg", stay apart. Some types are listed beside their own varieties, such as Kakigori.
- **Answers change between runs,** so a dish near a threshold can come and go. Lao Ban's Tofu Pudding went from 65% to 79% positive, though the prompt changed too.
- **Choices in the evaluation, all made before any score was seen:** a missed dish counts as wrong; one answer from the AI scores at most one dish; only sentences marked as being about food alone are used; "conflict" opinions are left out; the official test sentences are the ones kept aside, with 400 training sentences for tuning.
