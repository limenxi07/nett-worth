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

**24 December 2026: restaurants now use their own website first, asked for by the owner.** Photos only add promotions. Other places still use photos first. Google gives no separate menu link for any listing, so the website is the only lead.

| Restaurants' websites, 41 files from 5 restaurants | Result |
|---|---|
| Prices the app's model (Haiku 5.5) read, checked against the menus | 851 of 851 right |
| Official check: agreement with Sonnet 5.6 | 79.6% of 953 prices; pass mark 90%, so **Fail** |
| Dishes both models matched: same price | 100% of 759 |
| Same prices in each file, whatever the dish is called | 98.1% (photos: 56.2%) |

- **How the 851 were checked:** 470 by a script that looks for the price beside the dish name in the page's own text, with the 80 it could not settle read by hand. The other 381 (Shukuu, Unatoto and Cenzo's set lunch) were compared with the pages by eye, by Claude Opus 5.6 and not by a person. The evaluation read the pages afresh, so its Haiku count is 853. A second reading of Unatoto's pictures gave the same prices.
- **What was missed:** about 7 small priced lines, such as soft drinks, "mocktails $12" and beef add-ons, and a chef's menu priced as a range.
- **Why the official check fails:** wording. "Jameson" and "Jameson Whisky", or "(Glass)" and "[Barley] (Glass)", count as two different dishes. The scoring rule was fixed before the scores were seen, so it was not changed. The 98.1% was worked out afterwards and is an explanation, not a pass.
- **All 5 restaurants now have a menu**, and so do 17 of all 20 places. Unatoto is new: its menu is 22 pictures on its website.
- **Photos did not improve:** 47.5% agreement on the same 30 photos (46.9% before the prompt gained the promotion question). Freebie reviews scored 96.7% this time, a pass.
- **Promotions:** Unatoto has 3 and Cenzo 3. The AI's promotion flag was not evaluated. A promotion's end date is not checked, only that its photo is under 90 days old. Shukuu's Yaki Soba, on offer until 31 December, is in its main menu because it is in the same PDF.
- **Still wrong at the source:** Fortuna's site gives two prices for some 4-slice pizzas ($38 and "4 Slices $34"); the app shows the second. Bar-Roque's site has two versions of its menu with different prices, and the one linked first is used.
- **Fixed after review:** promotions on a website were mixed into the menu. A page could point to a file on this computer. A redirect to another site was followed without reading its robots.txt. A robots.txt that fails with a server error now means the site is left alone.
- **robots.txt:** as the standard (RFC 9309) says, a 4xx answer means no rules. Wix's picture store answers 403 for robots.txt but serves its pictures, so Unatoto depends on this.
- **Not read:** WebP pictures, pictures that load only on scrolling, and menus drawn by scripts.

**24 December 2026: promotion months and newer menus, asked for by the owner.** This replaces three points above.

- **Each promotion shows its month**, from when its photo was posted or its page last changed. This is not the date printed on the poster, which is not read. Over 90 days old is left out, now for website pages too.
- **The newer page wins when a website contradicts itself.** Bar-Roque's menus date from December 2026 and April 2025, so the old one is dropped. Its typical spend moved from $40–50 to $50–60.
- **Not solved: Fortuna's pizzas.** Both prices are on one page, so no date separates them, and none of its photos show prices. The app still uses the "4 Slices" price.
- **Fixed: one slow page erased a saved menu.** Shukuu's site stalled and its menu was deleted. Now, if any page fails to open, earlier readings are kept.
- **Fixed: a whole menu was called a promotion.** On a second reading, the AI flagged Shukuu's 148 dishes because the first page advertises an offer. Real promotions in the trial have 1 or 2 dishes, so more than 10 now counts as a menu.
- **Shukuu's lunch menu is still missing.** The PDF is 33 MB and the limit is 20 MB. It used to be cut short and sent to the AI, which found nothing. It is now left out.
- **A test sometimes fails:** `test_one_failed_call_keeps_the_answers_of_calls_made_at_the_same_time` in `tests/test_rate.py` failed once, then passed 16 times. Its code was not changed here.

**24 December 2026: stronger models tried on the 30 real photos, agreed by the owner.** 30 calls to Claude Opus 5.6. Sonnet's and Haiku's saved readings were reused. The scoring rule and photos did not change.

| Pair | Official agreement (pass mark 90%) | Same price where both read the dish | Same prices per photo, wording ignored |
|---|---|---|---|
| Haiku 5.5 and Sonnet 5.6 | 47.5% of 790 | 96.6% | 56.2% |
| Sonnet 5.6 and Opus 5.6 | **84.7% of 784, so Fail** | 99.8% | 91.4% |

- **Prices read:** Haiku 436, Sonnet 742, Opus 707. Sonnet reads the most, so Opus as the everyday reader has no clear benefit here.
- **Five photos with 73 of the 120 disagreements were checked by eye**, by Claude Opus 5.6 and not by a person. That is the same model as one of the two readers, so it is not independent.
  - Ah Zhong (3 photos): Opus skipped whole rows that are on the board, and Sonnet read them.
  - James' Quesadillas: Sonnet skipped 12 real prices, for bacon quesadillas and pork and beef burritos.
  - Gong He Guan, at an angle and blurred: Sonnet gave prices that cannot be read with confidence, and one for a dish whose price is outside the photo. Its $8.80 for Original Gui Ling Gao is $8.60 on a clearer photo. Opus left these out.
- **91.4% was worked out afterwards and is an explanation, not a pass.**
- **Nothing in the app was changed.** `model` in `ai.yaml` reads both reviews and menus. Reviews pass with Haiku, so switching only menus needs a separate setting, then about 340 Sonnet calls to read everything again.
- Opus's readings are saved in `eval/menus/real_photo_readings.json`. `eval/report.md` still compares Haiku and Sonnet, the models in `ai.yaml`.

**24 December 2026: menus are now read with Sonnet 5.6, agreed by the owner.** Reviews stay on Haiku 5.5. `ai.yaml` has a setting for each. All 295 photos and 41 website pages were read again (336 calls).

- **17 of 20 places still have a menu.** Hawker stalls gained the most: Ah Zhong 47 to 93 prices, James' Quesadillas 89 to 215, Rojak 25 to 42.
- **Changed prices, checked against the photos by eye** (by Claude Opus 5.6, not a person):
  - Sonnet fixed five at Uncle Louis, where Haiku had shifted prices by one row, two tarts at Petite Krumbs, one beer at Upward Taproom and one dessert at Gong He Guan.
  - For six rice bowl prices at James' Quesadillas, four Sonnet readings of different photos agree. Those photos were not checked by eye.
  - Sonnet got two wrong that Haiku had right, both on tiny signs: Canele at Petite Krumbs ($3.90, really $3.80) and Almond Soya Beancurd at Lao Ban ($2.60, really $2.50).
  - Only prices of dishes both models read were compared. Dishes only Sonnet read were not checked here.
- **Group Therapy got worse: 118 dishes to 9.** Nothing failed. For places that are not restaurants, the website is used only if photos give no menu. Haiku found none in the photos. Sonnet found 9 dishes, so the full website menu is no longer used. Its 118 dishes are still stored. Not changed, because it is a rule for the owner to decide.
- **Typical spend moves with what the AI calls a main.** Shukuu went from $28.46 to $22.85, same band, mostly because Sonnet calls fewer dishes mains. Fortuna went from $49.88 to $50.20, which crosses into the next band.
- **`eval/report.md` is out of date.** It tests Haiku as the menu reader. `make eval` has not been run with Sonnet, and website prices read by Sonnet have not been checked against the sites.
- **The flaky test is fixed.** `test_one_failed_call_keeps_the_answers_of_calls_made_at_the_same_time` assumed all three calls had started before one failed. It now waits for that. It passed 25 times in a row.

**24 December 2026: a cafe or bar now uses its website if it lists at least twice as many dishes as its photos.** The owner chose to use the website when it lists far more. "Twice" was picked while building it.

- Group Therapy went from 9 dishes back to a full menu of 125, read by Sonnet. No other place changed. It took 2 AI calls.
- Hawker stalls keep the old rule: their website is used only if photos give no menu.
- Cafes' and bars' websites are now opened on every `make menus`, even when photos already give a menu.
- Group Therapy's website menu was last changed in August 2025. Its prices match on all 8 dishes also read from an August 2026 photo.

**24 December 2026: `make eval` run again, with Sonnet 5.6 reading menus.** 156 AI calls, 41 of them to Opus 5.6. `eval/report.md` now describes the models the app uses.

| AI task | Before, with Haiku reading menus | Now, with Sonnet | Pass mark | Result |
|---|---|---|---|---|
| Generated menus, clean and distorted | 100% and 100% | 100% and 100% | 95% and 85% | Pass |
| Real menu photos | 47.5% agreement | 84.7% agreement | 90% | **Fail** |
| Restaurants' websites | 79.6% agreement | 84.7% agreement | 90% | **Fail** |
| Freebie and low-detail reviews (Haiku both times) | 96.7% | 100% | 90% | Pass |

- **The agreement scores before and now compare different pairs:** Haiku and Sonnet, then Sonnet and Opus. Both real menu scores being 84.7% is a coincidence.
- **On websites, the models differ almost only in wording.** Where both read a dish, 100% of prices are the same. Comparing only the prices on each page, 852 of 860 (99.1%) match. For example, one wrote "Classic Tarte Flambée" and the other "Alsatian Tarte Flambée (Classic)". This figure was worked out afterwards, so it is an explanation and not a pass.
- **Reviews did not really improve.** It is the same model and instructions, and only 20 reviews are kept aside, so one answer moves the score by 5 points.
- **Not checked:** Sonnet's website prices against the websites themselves. The earlier check of 851 prices was of Haiku's readings.

**24 December 2026: the agreement check now ignores wording, decided by the owner after seeing the scores.** The strict score is no longer in the report, also the owner's choice. The report says that the rule was changed and that both tests failed before.

| Test | Matched by name only | Wording ignored | Pass mark | Result |
|---|---|---|---|---|
| Real menu photos, Sonnet and Opus | 84.7% of 784 | 91.3% of 757 | 90% | Pass |
| Restaurants' websites, Sonnet and Opus | 84.7% of 927 | 99.1% of 860 | 90% | Pass |

- **How it works:** dishes are matched by name first, as before. Any left over are matched if they have the same price. One dish read at two prices is still a disagreement, and so is a dish only one model read.
- **Its weakness:** two different dishes at the same price can count as agreement, for example if each model missed the other's dish. Photos pass by only 1.3 points.
- **It still finds a weak reader:** under the new rule, Haiku and Sonnet agree on 54.9% of prices in photos, a fail.
- The earlier 91.4% compared only the prices in each photo. This rule is slightly stricter.
- Generated menus are still marked by name, because their right answers are known.
- No AI calls were made. The two sections of the report were written again from the saved readings.
