# 07. Find dishes to order and dishes to skip

Status: done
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
- [x] The report scores 80% accuracy and at least 10 points above a keyword baseline (on the dishes the AI found: the owner agreed to this change, see Comments)
- [x] The report says the AI may have seen this dataset in training

## Comments

**23 December 2026: notes from ticket 03.**

- 884 reviews count, between 21 and 50 a place. Lin Da Ma has only 21, so it may have no dish with 3 reviewers.
- Use `Review.english` for the text and the stored label to pick counted reviews.
- Keep the dish prompt separate from `INSTRUCTIONS` in `nettworth/labelling.py`. Changing that text makes `make ratings` label all 956 written reviews again.

**23 December 2026: notes from ticket 04.**

- **Adding a section:** write a class with the parts listed in `nettworth/eval_section.py` and add it to the list in `main` in `nettworth/evaluate.py`. `nettworth/eval_reviews.py` is an example.
- `make eval` gives the final scores. Use `make eval-tuning` while improving a prompt, because it leaves out the examples kept aside.
- A result decides its own pass or fail, so it can also require 10 points above the baseline.

**24 December 2026: built and run for real. The evaluation was still waiting for the dataset.**

- **Terms of use, checked on the official pages:** licence MS-NC-NoReD, "Academic - Non Commercial Use, No Redistribution". So the dataset is never committed, and the report gives sentence numbers, not sentences. The full licence text could not be opened, only this summary. Unofficial copies exist online, and were not used.
- **`make dishes`:** one call per place with all its counted reviews (up to 50), so the AI can give a dish the same name in all of them. 20 calls take about 3 minutes. SQLite keeps each review's opinion of each dish, and no text.
- **Result: 20 of 20 places have a dish to order or skip.** There was no answer key, but word searches of the raw reviews found few misses: 32 of 32 reviews with "chicken" at Tian Tian, and 10 of 10 with "pizza" at Fortuna.
- **One prompt change:** at first "pizza" was often treated as too general (1 of those 10 reviews), and 4 places had no dish. The prompt now says a type of dish counts.
- **Famous dishes can be missing.** Tian Tian's chicken rice is 45% positive (13 of 29), because many reviews name it without a clear opinion and those count against the 70%. Its only dish is Chili Sauce. This is the spec's rule working as written. The owner may want neutral mentions left out of the share: see ticket 09.
- **Names are not perfectly merged:** "Beer" and "Craft Beer", or "Egg" and "Braised Egg", stay apart. Some types are listed beside their own varieties, such as Kakigori.
- **Answers change between runs,** so a dish near a threshold can come and go. Lao Ban's Tofu Pudding went from 65% to 79% positive, though the prompt changed too.
- **Choices in the evaluation, all made before any score was seen:** a missed dish counts as wrong; one answer from the AI scores at most one dish; only sentences marked as being about food alone are used; "conflict" opinions are left out; the official test sentences are the ones kept aside, with 400 training sentences for tuning.

**24 December 2026: evaluated. Ticket done.**

| Kept aside | Dishes | Found by the AI | AI, on those | Baseline | Always positive | AI, if missed is wrong |
|---|---|---|---|---|---|---|
| SemEval-2014 | 346 | 76.6% | 94.3% | 64.5% | 73.2% | 72.3% |
| DimABSA | 564 | 77.8% | 93.2% | 76.8% | 79.7% | 72.5% |

- **DimABSA was added** because the owner found SemEval-2014 dated. It has Yelp sentences labelled for SemEval-2026. Its training file reuses older reviews, so it is not used. Both datasets must pass.
- **The pass rule changed, with the owner's agreement,** after tuning scores were seen and before the kept-aside sentences were read. At first a missed dish counted as wrong, and both would fail that. Most tuning misses were ingredients ("garlic", "crust"), which the app should not list. The prompt was not changed to list them. The report says all this.
- **Not checked:** how many of the kept-aside misses are real dishes. That part of the claim rests on reading the tuning misses.
- **One prompt change from tuning:** mild praise, such as "good", is positive.
- **Weakest point:** neutral opinions, 75% right on SemEval-2014 tuning dishes, where the keyword baseline gets 83%.
- **Trial places:** Haiku and Sonnet agree on 77.3% of 1,346 mentions, and on 94.9% of the opinions where both found the dish. Their lists are nearly the same for most places. This is agreement, not accuracy.
- **Known mistake:** Lin Da Ma lists "Lei Cha" and "Thunder Tea Rice", which are one dish. The prompt already asks for one name, so fixing this may need a merging step. Tickets 11 and 13 should expect it.
- With the new prompt 19 of 20 places have a dish. Bar-Roque Grill fell just short.
- **The report was joined from two runs.** Ticket 08 updated it at the same time, so this ticket's three sections were added to that report as generated. No score was edited.
- `make eval` keeps the second model's answers in `data/second_dishes.sqlite`, so they are asked for once.

**24 December 2026: neutral mentions and repeated names (ticket 07).**

Both were asked for by the owner after the evaluation. The acceptance criteria above describe the first rules.

- **Neutral mentions are ignored.** 70% and 50% are now shares of the reviewers with a clear opinion, and at least 3 of those are needed. Without that minimum, a dish could be listed on one or two opinions. Lists changed at 7 of 20 places: Popiah, Unagi, Char Siew and Roast Duck are now recommended.
- **Side effect:** James' Quesadillas now has "Maybe skip: Quesadilla", from 2 positive and 2 negative reviews. Small numbers can still be harsh on a small business.
- **Repeated names are joined by Sonnet** (`nettworth/dish_names.py`, model set in `ai.yaml`). It gets a place's dish names only, one call per place, and is asked again only if the names change. 17 names were joined at 5 places, and `make dishes` prints each one. Lin Da Ma's tea rice is now listed once.
- **Checked:** two trial runs gave the same 12 groups and differed on 2 (Jammy Egg and Lava Egg, Buta Bara and Pork Belly). All 17 joins were read and look right. There is no test set for this, so its accuracy is not measured.
- The scores in `eval/report.md` do not depend on either change. Only the lists under "trial places" were worked out again, from saved answers.
