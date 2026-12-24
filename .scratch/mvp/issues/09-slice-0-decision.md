# 09. Slice 0 report and go/no-go decision

Status: done
Blocked by: 03, 04, 05, 06, 07, 08, 25
Slice: 0
Spec: `.scratch/mvp/spec.md`, section 4 (slice 0), 6.2, 9
Needs from owner: Owner makes the decision

## What to build

Bring the trial results into one report so the owner can decide whether to start slice 1. No interface work starts before this passes.

## Acceptance criteria

- [x] Shows every check in the slice 0 table with its real result and pass or fail
- [x] Shows the date-night evaluation as its own check. If it fails, slice 1 can still start and the tag is held back until it passes
- [x] Projects Apify cost for 200 places from actual trial costs, and AI use both as a share of the Pro plan's limits and at paid API prices
- [x] Asks the owner which AI to use after the trial
- [x] Records how many of the 20 places have popular times
- [x] Marks each "Unverified" item in section 9 as confirmed, false or still open
- [x] For any failed check, applies or proposes the fallback in the table
- [x] Every label in section 6.4 is stored for the trial places before raw data is deleted
- [x] Once the trial is complete, the owner is asked whether to delete raw trial text and photos. They chose to keep them
- [x] The owner's decision is written under `## Comments`

## Comments

**23 December 2026: notes from ticket 03.**

- **Counted reviews check: passes.** 20 of 20 places have 20 or more; the pass mark is 15.
- **Reviews+ against Google:** on average 0.09 lower. 10 places are lower, 7 higher and 3 the same. The biggest drops are Tian Tian and Rojak · Popiah & Cockle (0.5 each). Part of the gap is that Reviews+ uses recent reviews and Google uses all of them.
- **What is left out is mostly praise.** Blank reviews average 4.67 stars and low-detail ones 4.79, against 4.32 for counted ones. This supports leaving them out.
- **AI use:** labelling 956 reviews took 48 calls and about 1% of the 5-hour allowance, measured to the nearest 1%. For the paid price, `claude -p` returns `total_cost_usd` with each answer, but the code does not record it yet.
- **Popular times:** 0 of 20 places (ticket 01).

**23 December 2026: notes from ticket 04.**

- **Freebie and low-detail check: passes.** 98.3% on the 20 reviews kept aside; the pass mark is 90%. Details are in `eval/report.md`.

**24 December 2026: notes from ticket 05.**

- **Update: 16 of 20 with website menus added, including 4 of 5 restaurants.** The next two points describe photos alone.
- **Readable menus from photos: 11 of 20, a pass by one place.** All 8 stalls have one, but only 3 of the 12 others and none of the 5 restaurants. The 200 places are mostly not stalls, so expect fewer than half to have a menu.
- The spec's fallback, Google's price range, is empty for all 20 places. Decide how restaurants get prices before slice 1. Options: a paid Apify price range, more photos per place, or the restaurant's own online menu.
- AI use: one call per photo, so 200 places need about 3,000 calls. The share of the Pro plan this uses was not measured.

**24 December 2026: notes from ticket 06.**

- **Generated menus: pass. Real menu photos: fail**, with 46.9% agreement against 90%. Slice 1 cannot start until this passes or the owner changes the check. Mostly Haiku 5.5 leaves out dishes that Sonnet 5.6 reads. Details are in ticket 06.
- **Question from the owner:** should the app cover restaurants only? Stall prices were as consistent as others where both models read them, and all 8 stalls have a menu from photos, against 0 of 5 restaurants. Restaurants depend on their websites (4 of 5), and reading those has not been evaluated.
- Try any stronger model on the 30 photos before raw photos are deleted.

**24 December 2026: restaurants' websites were tried and evaluated.** Details are in ticket 06.

- **17 of 20 places have a menu, including all 5 restaurants.**
- **Website prices are reliable:** 851 of 851 were right when checked against the menus. The two-model check still scores 79.6% and fails, mostly because the models word dish names differently.
- **Photos are the remaining weakness:** 47.5% agreement, and Haiku reads 436 prices where Sonnet reads 742.
- Decide whether the agreement check should ignore wording. It counts against websites, where the prices are right.

**24 December 2026: Sonnet 5.6 against Opus 5.6 on the 30 photos.** 84.7% agreement, up from 47.5% with Haiku, but still under 90%. Details are in ticket 06. For the owner to decide:

- Whether to read menus with Sonnet instead of Haiku. Recommended.
- Whether the check should ignore wording. With wording ignored this pair scores 91.4%. Changing the check after seeing scores must be said openly in the final report.

**24 December 2026: the owner chose Sonnet 5.6 for menus.** Everything was read again. Details are in ticket 06. Before deciding slice 0:

- Done: `make eval` was run again with Sonnet. Generated menus and reviews pass. Real photos and websites both fail, each with 84.7% agreement against 90%. With wording ignored they score 91.4% and 99.1%, worked out afterwards.
- Done: a cafe's or bar's website is now used when it lists at least twice as many dishes as its photos. Group Therapy is back to a full menu.
- Done: the owner chose to ignore wording in the agreement check, after seeing the scores. Real photos now pass with 91.3% and websites with 99.1%. By name only, both scored 84.7% and failed. Say this openly in the decision.

**24 December 2026: notes from ticket 08.**

- **Aircon check: passes,** with 12 of 13 answers right and 7 Unknown. The owner changed the rule to accept one piece of evidence after the first score (6 of 6, with 14 Unknown). Say this openly in the decision.
- **The 60% aircon target looks reachable.** All 60 picked stalls get their centre's value, so 60 of the 140 other places are needed (43%). In the trial, 9 of the 12 others have an answer (75%), and they were picked evenly from those 140. It is a small sample.
- Labels for aircon, CDC vouchers, queues, cuisines and categories are stored for all 20 trial places.
- AI use: 48 calls for reviews and 295 for photos, so 200 places need about 3,500 calls. The share of the plan this uses was not measured.
- `make clean-raw` also deletes the aircon test places' reviews and photos. The report can still be written afterwards from `eval/aircon/readings.json`.

**24 December 2026: notes from ticket 07.**

- **Dish opinions check: passes on both datasets.** 94.3% on SemEval-2014 and 93.2% on DimABSA, each at least 16 points above the baseline. **Say openly in the decision that the pass rule changed after tuning scores were seen:** it now judges only the dishes the AI found. Under the first rule, where a missed dish is wrong, the scores are 72.3% and 72.5%, which fail.
- 19 of 20 places have a dish to order or skip. The exception is Bar-Roque Grill.
- **Done: the owner decided that neutral mentions do not count** towards the 70% or the 50%. Tian Tian's chicken rice is still not listed, at 67% (16 of 24 clear opinions).
- AI use: two calls per place, one to read reviews and a short one to join repeated names, so 200 places need about 400 calls. The share of the plan this uses was not measured.
- The SemEval-2014 dataset can be used for academic, non-commercial work but not shared. It needs a free account, which the owner made.

**24 December 2026: notes from ticket 25.**

- **Date night check: passes, but only just and on weak evidence.** 4 of 5 assessed places are right (80%), 15 of 20 could not be assessed, and a simple search for words like "romantic" in reviews was right for 19 of 20. Say this openly in the decision. It does not block slice 1.
- **Expect very few tags.** 9 of the 12 trial places that are not Hawker have too few photos of the room, and none has the tag. Options are in ticket 25.
- AI use: one call for each photo of a place that is not Hawker, so about 2,100 for 140 places at 15 photos each. The share of the plan this uses was not measured.
- Date night scores are stored for all 20 trial places. Decide about reading more photos before raw data is deleted, because the links to them are in the raw reviews.
- `make clean-raw` also deletes the date night test places' reviews and photos. The report can still be written afterwards on this computer.

**24 December 2026: date night changed after the notes above (ticket 25).**

- **Date night check: passes,** with 12 of 13 assessed places right and 7 not assessed. The owner let reviews give the tag after the first score (4 of 5, with 15 not assessed), so say openly that it is no longer an independent test.
- **Decide whether to keep scoring photos.** For 200 places it needs about 2,100 AI calls, and so far it has not given any place a tag that its reviews did not. Without it, the tag would need no AI.
- **Models:** `ai.yaml` now uses the latest version of each model. If a new one comes out before the decision, run `make eval` again.

**24 December 2026: photo scoring for date night was dropped (ticket 25).** This replaces both sets of notes above about date night.

- **Date night check: passes, 19 of 20 (95%), from reviews and without AI.** The rule was chosen after scores were seen, so say openly that it is not an independent test.
- It adds no AI calls to the projection for 200 places. There is no decision left to make about photos.

**24 December 2026: the owner's decision is go. Slice 1 can start with ticket 10.** The full results are in `eval/slice-0.md`.

- **Go:** the review, AI evaluation, menu, date night and Apify cost checks pass. Five AI tests pass under rules that changed after scores were seen. The owner was told this before deciding.
- **AI after the trial:** the owner's Pro plan, for all 200 places, with no charge. The AI cost check passes only because of this: at paid prices the first load costs US$25 to US$57, against a limit of US$10 a month.
- **Haiku check:** Haiku will first pick the photos that show a price, so Sonnet reads only those. Tried once on the trial's photos: it kept all 54 that show a price and sent on 21 of 90 others. It is not built yet; that is in ticket 13.
- **Raw data: the owner was asked and chose to keep it for now.** So this ticket stays open on that one point, which does not block slice 1. Ask again once the Haiku check is built and tested in ticket 13. `data/raw` has 984 files, about 366 MB.
- **Surprise:** reading menus is about 90% of the paid cost, and most of that is spent on photos with no menu.
- **Mistake:** a script fault ran most of the cost sample twice, so measuring took 117 calls instead of about 60, plus 144 for the Haiku check. All were on trial data and the Pro plan, with no charge.
- **Still unverified:** the exact share of the Pro plan that 200 places use, and how many website pages they have. The GoWhere list (ticket 20) and OneMap ride times (ticket 16) are open.

**24 December 2026: notes from ticket 13.** The Haiku price check is built and tested (ticket 13): it kept all 53 photos that show a price. **Ask the owner whether to delete the trial's and test places' raw data,** then close this ticket. Deleting it means a new prompt or model can no longer be tried on those photos.

**24 December 2026: the owner chose to keep the trial's and test places' raw data for good.** So this ticket is done. Do not run `make clean-raw`.
