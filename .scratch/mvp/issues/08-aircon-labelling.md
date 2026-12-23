# 08. Label aircon, CDC, queues and categories, and evaluate aircon

Status: ready-for-agent
Blocked by: 02, 04
Slice: 0
Spec: `.scratch/mvp/spec.md`, stories 6, 7 and 8, 6.4, 6.7, 6.12, 8.1
Needs from owner: OK for the cost of collecting any test places outside the trial

## What to build

Label everything else that comes from reviews and photos in one pass, then apply and evaluate the aircon rules. Raw data is deleted after each run, so nothing can be labelled later. Slices only decide what is shown: categories in ticket 10, aircon in 19, CDC vouchers in 20 and queues in 21. Date night photos are scored in ticket 25.

## Acceptance criteria

- [ ] Each review record stores labels for aircon, CDC vouchers accepted or not, queues with their mealtime (the five in section 6.9), and mentions of cuisines, coffee, matcha, desserts and alcoholic drinks
- [ ] Each photo record stores its aircon label
- [x] Aircon needs at least 2 pieces of evidence with at least 80% agreement, giving Yes, No or Partial; otherwise Unknown. Unit tested
- [x] Reviews and photos that disagree give Unknown
- [ ] Stalls in a hawker centre use the centre's value from `areas.yaml`
- [ ] The evidence count is stored, e.g. 3 reviews and 2 photos
- [ ] The 20 test places are fixed before any prompt tuning and are not trial places. Prompts are tuned on the trial places, and the test places are used only for the final score
- [ ] The evaluation uses 10 open-air hawker stalls and 10 restaurants in air-conditioned malls, without telling the AI where they are or using the centre-wide value
- [ ] The report scores answers other than Unknown against 85% correct, and also shows how many were Unknown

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
