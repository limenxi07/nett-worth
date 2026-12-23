# 08. Label aircon, CDC, queues and categories, and evaluate aircon

Status: done
Blocked by: 02, 04
Slice: 0
Spec: `.scratch/mvp/spec.md`, stories 6, 7 and 8, 6.4, 6.7, 6.12, 8.1
Needs from owner: OK for the cost of collecting any test places outside the trial

## What to build

Label everything else that comes from reviews and photos in one pass, then apply and evaluate the aircon rules. Raw data is deleted after each run, so nothing can be labelled later. Slices only decide what is shown: categories in ticket 10, aircon in 19, CDC vouchers in 20 and queues in 21. Date night photos are scored in ticket 25.

## Acceptance criteria

- [x] Each review record stores labels for aircon, CDC vouchers accepted or not, queues with their mealtime (the five in section 6.9), and mentions of cuisines, coffee, matcha, desserts and alcoholic drinks
- [x] Each photo record stores its aircon label
- [x] Aircon needs at least 1 piece of evidence (changed from 2 by the owner, see the last comment) with at least 80% agreement, giving Yes, No or Partial; otherwise Unknown. Unit tested
- [x] Reviews and photos that disagree give Unknown
- [x] Stalls in a hawker centre start from the centre's value from `areas.yaml`
- [x] The evidence count is stored, e.g. 3 reviews and 2 photos
- [x] The 20 test places are fixed before any prompt tuning and are not trial places. Prompts are tuned on the trial places, and the test places are used only for the final score
- [x] The evaluation uses 10 open-air hawker stalls and 10 restaurants in air-conditioned malls, without telling the AI where they are or using the centre-wide value
- [x] The report scores answers other than Unknown against 85% correct, and also shows how many were Unknown

## Comments

**23 December 2026: notes from ticket 03.**

- **Evidence from reviews is thin.** A rough keyword search found aircon in 11 reviews across 5 places, vouchers in 1 review, and queues or crowds in 37 reviews across 14 places. Expect many Unknowns, with aircon relying mostly on photos and `areas.yaml`.
- Keep these prompts separate from `INSTRUCTIONS` in `nettworth/labelling.py`. Changing that text makes `make ratings` label every review again.
- The `labels` table holds one Reviews+ label per review, so these labels need their own storage.

**23 December 2026: notes from ticket 04.**

- **Adding a section:** write a class with the parts listed in `nettworth/eval_section.py` and add it to the list in `main` in `nettworth/evaluate.py`. `nettworth/eval_reviews.py` is an example.
- `make eval` gives the final scores. Use `make eval-tuning` while improving a prompt, because it leaves out the examples kept aside.
- All 20 aircon test places are for the final score only, so this section makes no calls in a tuning run and needs to say so in its result.

**24 December 2026: note from ticket 06.** `Section.run` now receives `AI`, which has `ask` for text and `ask_about_file` for photos.

**24 December 2026: started, not finished.** Branch `ticket-08-aircon-labelling` starts from `main`, without ticket 07.

- **Done:** the aircon rule, `decide_aircon` in `nettworth/aircon.py`, with unit tests. Nothing calls it yet, and no AI has been used.
- **How "disagree" was read:** the final answer must be the most common one among the reviews and also among the photos. So 8 reviews saying Yes and 2 photos saying No give Unknown, even though 80% agree.
- **Still to do:** the prompts and storage for review and photo labels, centre values in `areas.yaml` (`decide_aircon` accepts one, but none is set), storing the answer with its evidence count, choosing the 20 test places, and the evaluation.
- **Needs the owner:** OK for the cost of collecting the 20 test places.

**24 December 2026: labelling built and run on the trial places. The evaluation is built but not run.**

- **`make labels`:** 48 calls for 956 reviews and 295 for photos, about 3 minutes, with Haiku 5.5. A second run only reads what changed. Labels are in the tables `review_topics`, `photo_aircon` and `place_aircon`, with no review text.
- **Aircon answers: 9 of 20 places.** 8 are stalls using their centre's value. Only 1 of the 12 others has an answer, because evidence is scarce: nearly all photos are close-ups of food. A look through the photos marked Unknown found few that show a dining area.
- **One prompt change, made on the trial places:** outdoor seats were read as "no aircon" even when there is a room inside. Outdoor seats alone now say nothing.
- **The rule itself causes most other Unknowns.** At six places some evidence says Yes and some Partial. These do not conflict, because a photo of the room cannot show the tables outside, but the 80% rule treats them as disagreeing. Raised with the owner.
- **Dates are not used.** One trial place is affected: Izakaya Unatoto, where reviews in July to September 2026 complain of broken aircon and the newest photos show an ordinary closed room. Photos cannot show whether aircon works. Raised with the owner.
- **Answers change between runs:** the same photo of Izakaya Unatoto went from Yes to No, though the prompt changed too.
- **Other labels:** 1 review mentions CDC vouchers. Queues are mentioned mostly without a time, so tickets 20 and 21 should expect little from reviews.
- **Centre values:** Maxwell and Amoy Street are No. Lau Pa Sat is Unknown, because sources online disagree about whether part of it has aircon.
- **Test places:** the 20 are fixed in `eval/aircon/places.yaml`, with how they were chosen, before any of their data was collected. `make aircon-test-places` collects them, for about US$0.12 at most.

**24 December 2026: rules changed by the owner, evaluation run. Ticket done.**

- **Two rules changed, before any test data was collected.** If the newest 3 pieces agree, older ones cannot overrule them, so newly installed aircon shows up. Yes and Partial no longer conflict. Both are in section 6.7 of the spec.
- **How the two rules combine:** if the newest 3 say Yes, older "No" is dropped but older "Partial" still counts, because a new photo of the room cannot show the tables outside.
- **Trial places: 16 of 20 have an answer,** up from 9: 8 stalls from their centre and 8 of the 12 others. Izakaya Unatoto is now Yes, but photos cannot prove that its aircon was repaired.
- **Evaluation: passes, with 6 of 6 answers right and 14 Unknown.** This is weak evidence, because so few places got an answer. The keyword baseline answered for 1 place, correctly.
- **Restaurants in malls: only 4 of 10 have an answer.** With stalls using their centre's value, the 60% target in section 10 is at risk. See ticket 09.
- **Not tested:** Partial answers, because no test place has both kinds of seating.
- **Cost:** 1,200 reviews and 296 photos. Apify's monthly total rose by about US$0.006 just after the run, and may settle higher.
- The sentence in the report about weak evidence was added to the code and to `eval/report.md` by hand after the run, to avoid 100 more AI calls. No score was changed.
- **The report combines two runs from the same day.** Another session had already run and published the menu and review sections, so its results were kept, and the aircon section was written from its own stored readings. In this ticket's own run the freebie check scored 95%, also a pass.

**24 December 2026: values for malls added, and Lau Pa Sat set to No, both asked for by the owner.**

- **Why places are Unknown:** too little evidence, not conflicting evidence. Of the 14 Unknown test places, 7 had nothing and 7 had one review or photo, where the rule needs 2. The 4 Unknown trial places are the same: 3 had nothing and 1 had one photo.
- **Set by hand, not scraped.** Reviews of a mall describe the whole building, including its outdoor parts, and would cost AI calls to learn one fact that rarely changes.
- **By floor, not whole mall.** A review of Guoco Tower mentions outdoor seating on its first floor, so ground floors get no mall value. A place's own evidence always comes first.
- **Sources:** Guoco Tower's aircon was confirmed online. None was found for 100AM, Downtown Gallery, One Raffles Place or Marina One, which are assumed to have it as enclosed malls.
- **Small effect:** 5 of the 200 picked places are on these floors, and no trial answer changed. All 10 mall test places would now be Yes in the app. The evaluation does not use mall values, or it would be marking its own answers.
- The report's wording was updated by hand to match the code. No score was changed.

**24 December 2026: one piece of evidence is now enough, and buildings give a default. Decided by the owner.**

- **One review or photo gives an answer.** Conflicting evidence is still Unknown, unless the newest 3 pieces agree.
- **How reliable one piece is:** 10 places whose answer is known have exactly one, and it is right for 9. The wrong one is a photo of an Amoy Street stall read as Partial.
- **Defaults:** stalls start from No and places in malls from Yes. This replaces the fixed value for centres, so photos and reviews are now checked against it. Because 1 in 10 single pieces was wrong, contradicting a default takes 2. One mention of outdoor seats still makes a mall place Partial.
- **Malls now include ground floors and Marina One's upper floors,** which covers 12 of the 200 picked places instead of 5. A place there with outdoor tables that nobody has mentioned or photographed will wrongly show Yes instead of Partial.
- **Trial places: 17 of 20 have an answer.** nesuto is new, from one photo.
- **Evaluation: passes, 12 of 13 answers right (92.3%), 7 Unknown.** The keyword baseline had 1 right of 2. The rule changed after the first score was seen, and the report says so. Defaults are not used in the evaluation.
