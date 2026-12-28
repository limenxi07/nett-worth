# 21. Show when places are crowded

Status: done
Blocked by: 11, 13
Slice: 3
Spec: `.scratch/mvp/spec.md`, story 7, 6.9
Needs from owner: None

## What to build

Show busy periods from popular times, falling back to review mentions. The queue labels are already stored by `make refresh` (ticket 13).

## Acceptance criteria

- [x] With popular times, shows the two busiest days with their peak hours and mealtimes, e.g. "Fri, lunch (12–2 pm)", where a peak is 80% or more of the busiest hour. Unit tested
- [x] Mealtimes are Breakfast, Lunch, Tea, Dinner and Supper, with the hours in section 6.9. An hour that spans two mealtimes takes the one it starts in, so 5 pm is Tea. Unit tested, including Supper past midnight
- [x] Otherwise, 3 or more reviews mentioning queues at the same mealtime show e.g. "Reviews mention queues at lunch"
- [x] Otherwise shows "Unknown"
- [x] Shows when peak times were last updated
- [x] Never described as live

## Comments

**23 December 2026: notes from ticket 03.**

- No listing has popular times (0 of 662, ticket 01), so review mentions are the only source for now. A rough keyword search found queues or crowds in 37 reviews across 14 of the 20 places, before asking for 3 that agree on a mealtime. Expect many Unknowns.

**24 December 2026: notes from ticket 08.**

- Labels are in `Topics.queues`. Of the queue mentions in the trial, 40 give no time and 26 name a mealtime, mostly Lunch (11) or Dinner (10).

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**28 December 2026: built and tested.**

- **Result: all 20 trial places show "Unknown".** None has popular times, and none has 3 reviews that name the same mealtime. The most is 2, at 3 places for Lunch (Tian Tian, Petite Krumbs, Cenzo) and 3 for Dinner (Rojak · Popiah & Cockle, Ah Zhong, Cenzo). Tian Tian also has 2 for Breakfast. The rule was not loosened to get more answers.
- **An idea for the owner, not built:** most reviews that mention a queue do not say when. At 9 of the 20 places at least 3 reviews mention one, with or without a time (14 at Tian Tian, 7 at Ah Zhong and at Cenzo). "Reviews mention queues", with no mealtime, would answer for those 9. The spec asks for a mealtime, so this would change it. **The owner decided on 28 December 2026 to ignore queue mentions with no time for now,** so those places stay Unknown.
- The rules are in `nettworth/peak_times.py`. The answers are worked out by `make places` from stored labels, so nothing needs reading again.
- **Decided here, because the spec did not say** (now in section 6.9):
  - A day is as busy as its busiest hour, not its total. Otherwise a day that is steady but never full could push out the day with the busiest hour.
  - A day with no peak hour is left out, so there may be only one.
  - Every stored review counts, as for aircon, not only the ones Reviews+ uses. In the trial it makes no difference to any answer.
- **"Last updated"** is the day the listing was collected for popular times, or the day the reviews were collected otherwise. A place shows it even when the answer is "Unknown", because that is when it was last checked.
- If some reviews were never collected or read for queues, and the others give no answer, `make places` prints "NEEDS ATTENTION". If the others do give a mealtime, it is shown without a warning, as dishes are, though another mealtime could be missing. `make refresh` does not publish with a label missing.
- **Corrections:** `peak_times.busiest`, `peak_times.queue_mealtimes` and `peak_times.updated`. Corrected busiest days replace what reviews say, and "none" brings it back. If the owner types mealtimes for a place that has busiest days, the app shows both, so that no correction is lost silently.

**Not verified: popular times on real data.** Every test of them uses invented figures. What is known:

- The scraper's source (v1.32.0) writes `popular_times` as day, then hour from 0 to 23, then 0 to 100. `Listing.popular_times` keeps that as it is.
- Its own sample pages, from places outside Singapore, have days that run from 6 am to 11 pm. One place that is open all night has days that start at midnight instead.
- **Known limit:** the scraper does not keep the order of the hours, so the app cannot tell whether 1 am listed under Friday means early Friday or the night of Friday. It assumes the night of Friday. This matters only for places with a peak after midnight. Check it if a listing ever has popular times.

**28 December 2026: reviewed, against the spec and against the project's standards.** The rules had no bugs. Fixed: corrected busiest days now replace what reviews say, corrections no longer accept impossible hours or one day twice, and three notes that said more than the code does. Left as it is: `busiest` holds finished lines of text, not separate hours, because that is all the app needs. If ticket 23 or 27 needs hours, change `nettworth/peak_times.py`.
