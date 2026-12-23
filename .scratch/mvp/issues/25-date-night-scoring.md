# 25. Score places for date night and evaluate it

Status: done
Blocked by: 02, 04, 05
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 15, 6.13, 8.1
Needs from owner: OK for the cost of collecting photos of the 20 test places

## What to build

Score photos of each place, apply the date night rules and evaluate them. This is built in slice 0 because photos are deleted after each run; the tag appears in the app in ticket 26. Explain the evaluation as it is written, since the owner must be able to explain it.

## Acceptance criteria

- [x] Uses only photos that show the place itself, not close-ups of food or menus
- [x] The AI scores each usable photo from 1 to 5 on lighting, decor, comfort and spacing of seating, and tidiness, and is told to ignore the people in it
- [x] A place gets the tag if its average across all four and all photos is 4.0 or more. Unit tested at the boundary
- [x] Fewer than 3 usable photos gives no tag, stored as "not assessed". Unit tested
- [x] Hawker places are not assessed. Unit tested
- [x] Photo scores and the place's score are stored as internal
- [x] The evaluation uses 10 restaurants from published lists of romantic restaurants in Singapore, with the lists recorded, and 10 fast-food or food-court outlets. It judges photos only and skips the Hawker rule, so food-court outlets are scored
- [x] The 20 test places are fixed before any prompt tuning and are not trial places. Prompts are tuned on the trial places, and the test places are used only for the final score
- [x] The report scores assessed places against 80% correct, compares them with a simple non-AI baseline, and shows how many could not be assessed
- [x] The report says date night is a matter of taste and that the test compares clear extremes
- [x] A failed evaluation is reported as failed and does not block slice 1
- [x] No photo is committed

## Comments

**23 December 2026: notes from ticket 03.**

- **`ask` in `nettworth/ai.py` takes text only** until ticket 05 adds photos.
- Expect scores to vary between runs, as ticket 03's labels did. That matters most near the 4.0 pass mark.

**23 December 2026: notes from ticket 04.**

- **Adding a section:** write a class with the parts listed in `nettworth/eval_section.py` and add it to the list in `main` in `nettworth/evaluate.py`. `nettworth/eval_reviews.py` is an example.
- `make eval` gives the final scores. Use `make eval-tuning` while improving a prompt, because it leaves out the examples kept aside.
- All 20 date night test places are for the final score only, so this section makes no calls in a tuning run and needs to say so in its result.

**24 December 2026: built and evaluated. Ticket done.**

- **The evaluation passes, but only just, and it is weak evidence.** 4 of 5 assessed places are right (80%, and the pass mark is 80%). 15 of the 20 could not be assessed. Of the 10 romantic restaurants, 2 were assessed: JAAN got the tag, and SUSHISAMBA just missed it. The other 3 right answers are "No tag" for fast food and food courts. One more mistake would have failed it.
- **The baseline did better.** Looking for "romantic", "date night", "anniversary" or "candlelit" in a place's 60 newest reviews was right for all 5 assessed places and for 19 of all 20, with no AI. Its one mistake was Chick-fil-A.
- **The cause is too few photos of rooms.** Customers photograph food. On the trial places 14 of 180 photos show the room, so 9 of the 12 that are not Hawker are not assessed. None has the tag. 164 of the 180 were looked at by eye, as small pictures, and the AI's sorting looked right apart from two close-ups of food with a room behind them.
- **For the owner to decide before ticket 26:** keep photos only, as built, and expect very few tags; read more photos, since reviews already collected hold 34 to 262 a place and only 15 are used; or use review words, alone or with photos. Any change comes after seeing this score, so the report must say so, and the 20 test places are no longer an independent test.
- **Test places:** committed in `eval/date_night/places.yaml` before anything about them was collected, with the lists and rules used to pick them. The ends of the Tatler and Eatbook lists were read from a summary of the page. Only JAAN needs one of those entries to be on two lists. Time Out refused automated reading and Coconuts did not load, so neither was used.
- **The instructions were not changed after the first run on the trial places.** No trial place is an obvious date night restaurant, so nothing showed whether 4.0 is within reach for one.
- **The instructions ask for scores "as someone choosing a place for a quiet, romantic dinner would".** The spec lists only the four qualities.
- **Scores are not in the repository,** because section 6.14 makes them internal. They are in SQLite for trial places and in `data/date_night_test_readings.json` for test places, so only this computer can write that report section again without collecting photos.
- **Commands:** `make date-night` and `make date-night-test-places`. `collect_aircon_test.py` became `collect_test_places.py`, which serves both tests.
- **Scores from an older prompt or model are ignored,** never averaged with new ones.
- **Cost:** US$0.027 for 1,200 reviews, and 180 + 286 AI calls on the Pro plan.
- **The whole evaluation was run again.** Every section still passes. SemEval-2014 moved from 94.3% to 93.7%, because answers vary between runs. The date night section was then written again from its saved answers, to leave out scores and add the breakdown by kind of place. No result changed.
- **Not tested:** ordinary restaurants between the two extremes, and whether the same photo gets the same score twice.

**24 December 2026: reviews can now give the tag too, decided by the owner.** The acceptance criteria above describe the first rule.

- **The rule:** photos that average 4.0, or 2 of the newest 60 reviews saying "romantic", "date night", "anniversary" or "candlelit". "Not romantic" and "unromantic" do not count. The owner chose not to read more photos.
- **Why 2 reviews:** on the trial places, Shukuu has two real mentions of a date night, and Bar-Roque Grill has one anniversary, with two children. One review had also wrongly tagged Chick-fil-A in the first evaluation.
- **Evaluation: passes, with 12 of 13 assessed places right (92.3%), 7 not assessed.** The tag went to 9 of 10 romantic places and 0 of 10 ordinary ones. SUSHISAMBA is still missed, with one review and photos just short. **This is no longer an independent test:** the words were already known to do well on these places.
- **Photos added nothing here.** Every place with the tag has it from reviews, including JAAN, the only one whose photos also pass. The same is true of the trial places. See ticket 09.
- **Trial places:** Shukuu now has the tag. No other does.
- No photo was scored again. The report's aircon and date night sections were written from saved answers.
- **If a newer model comes out after photos are deleted,** their old scores are kept and used with new ones, as for the other labels. Otherwise a new version would take tags away. This replaces the note above about ignoring older scores.

**24 December 2026: models are no longer fixed versions, asked for by the owner.**

- `ai.yaml` now says `haiku`, `sonnet` and `opus`. Claude Code takes these to mean the latest version of each. Today they are the same versions as before (Haiku 5.5, Sonnet 5.6, Opus 5.6), and no saved answer had to be read again.
- Each command first makes one tiny AI call per model to find the exact version, and saves that with its answers. So a new version is noticed, and answers are never credited to the wrong one. The report names the versions tested.
- **The catch:** a new version can change scores without any change to the code, and is used before anyone has tested it unless `make eval` is run first.

**24 December 2026: photo scoring dropped by the owner.** The acceptance criteria and the notes above about photos describe rules that are no longer used.

- **The rule now:** 2 of the newest 60 reviews that suggest a date night. It needs no AI. Every place that had the tag keeps it, so no answer in the app changes.
- **Evaluation: passes, 19 of 20 (95%).** Without photos, every place is judged. The tag went to 9 of 10 romantic places and 0 of 10 ordinary ones, the same as before. SUSHISAMBA is missed, with one review. Needing only 1 review also scores 95%, but then the mistake is Chick-fil-A. It is still not an independent test, because the rule was chosen after scores were seen.
- **"Not assessed" now means a Hawker place only.** Any other place without enough reviews has no tag.
- **Kept on this computer, and used by nothing:** the old photo scores, in the table `photo_date_night` in `data/nettworth.sqlite` and in `data/date_night_old_photo_scores.json`. They can be deleted.
- `score_date_night.py` became `tag_date_night.py`.
