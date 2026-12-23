# 06. Evaluate menu reading

Status: done
Blocked by: 04, 05
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 8.1
Needs from owner: Choose the second AI model. Ask first; Gemini's free tier was suggested, but Google may use what is sent and people may review it

## What to build

Add the two menu sections to the evaluation: generated menus with known answers, and two models compared on real photos.

## Acceptance criteria

- [x] 100 menu images are generated from known dishes and prices, half with blur, tilt, glare or unusual fonts
- [x] Exact price match is scored against 95% on clean and 85% on distorted images
- [x] 20% of the generated set is kept aside for the final score
- [x] Two different AI models read the same 30 real menu photos independently, before the photos are deleted, scored against 90% agreement
- [x] The report says "agreement", never "accuracy", for the two-model comparison
- [x] The report says generated menus are easier than real photos
- [x] No real photo is committed

## Comments

**23 December 2026: notes from ticket 04.**

- **Adding a section:** write a class with the parts listed in `nettworth/eval_section.py` and add it to the list in `main` in `nettworth/evaluate.py`. `nettworth/eval_reviews.py` is an example.
- `make eval` gives the final scores. Use `make eval-tuning` while improving a prompt, because it leaves out the examples kept aside.
- The "Pro plan" message in `evaluate` assumes no call is paid. If the second model is paid, print its estimated cost too.
- Commit the test set before the AI sees it, so the history shows it was fixed first.

**24 December 2026: notes from ticket 05.**

- Website pages and PDFs use the same rules with a different opening (`PAGE_INSTRUCTIONS`). Consider adding a few PDFs to the test.
- Call `read_file` in `nettworth/menu_reading.py` with `connect_to_files` from `nettworth/ai.py`. `Section.run` only receives the text `Ask`, so it needs a way to pass the photo version too.
- Include the faults seen on real photos: tilted boards where prices shift a row, several prices per dish, small text at the far side of an angled photo, and glare.
- About 40 of the 295 trial photos have any priced items, so 30 real menu photos are only just available. Several are repeats of the same board.
- **Prompt wording to fix:** "Prices include GST, subject to 10% service charge" fits both "nett" and "added". It should be "added". No trial menu says this. Any prompt change makes `make menus` read all 295 photos again.

**24 December 2026: built and run for real. Ticket done, but one of its two checks fails.**

| Check | Score | Pass mark | Result |
|---|---|---|---|
| Generated menus, clean, kept aside | 100% of 163 prices | 95% | Pass |
| Generated menus, distorted, kept aside | 100% of 167 prices | 85% | Pass |
| Real photos, Haiku 5.5 and Sonnet 5.6 | 46.9% agreement on 787 prices | 90% | **Fail** |

- **Second model:** the owner chose Claude Sonnet 5.6 on the Pro plan. Both models come from one company, so they may share mistakes. The report says so.
- **Why real photos fail: Haiku leaves dishes out.** It read 443 prices and Sonnet 726. Where both read a dish, 96.6% of prices are the same.
- **Three photos checked by eye** (one each of Ah Zhong, James' Quesadillas and Gong He Guan): most dishes only Sonnet read are really there. On Gong He Guan's board, Haiku read Mango Gui Ling Gao as $5.80, and the photo says $6.80. On another James' photo Haiku shifted bowl prices by a row. Sonnet is not perfect: it read Original Gui Ling Gao as $8.80, and a clearer photo says $8.60.
- **Hawker stalls are not less exact, but more is missed.** Where both read a dish, prices are the same for 96.7% at stalls (19 photos) and 96.1% elsewhere (11 photos). Counting dishes only one model read, agreement is 43% and 73%.
- **Some of the gap is naming.** "Mexican Rice Bowl" and "Rice Bowl / Salad Bowl" count as different dishes. How much this lowers the score was not measured.
- **The generated menus are too easy to tell models apart.** Haiku got every price right, even tilted ones. They show the basic reading works, and no more.
- **The scoring rule was fixed before any score was seen:** a dish only one model read is a disagreement. The spec's "90% of prices agree" could also mean only dishes both read, which would pass at 96.6%. That reading was not adopted, because it would hide the missed dishes.
- **Matching was corrected after review, before any score was seen.** Missing one dish used to shift every numbered size after it.
- **Prompt:** "includes GST, subject to service charge" is now "added". The charges note was read correctly on all 100 generated images, but some use almost the same words as the prompt. The next `make menus` will read all 295 photos again.
- **Not tested:** PDFs and website pages.
- What both models read is in `eval/menus/real_readings.json`, so the report can be rebuilt after the photos are deleted. A new model needs the photos, so choose it before `make clean-raw`.
- **Suggested next step, following the spec's "try a stronger model":** read menus with Sonnet, and check it against Claude Opus 5.6 on the same 30 photos. Swapping Haiku for Sonnet alone cannot change the score, because it compares the same two models.
