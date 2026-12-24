# 21. Show when places are crowded

Status: ready-for-agent
Blocked by: 11, 13
Slice: 3
Spec: `.scratch/mvp/spec.md`, story 7, 6.9
Needs from owner: None

## What to build

Show busy periods from popular times, falling back to review mentions. The queue labels are already stored by `make refresh` (ticket 13).

## Acceptance criteria

- [ ] With popular times, shows the two busiest days with their peak hours and mealtimes, e.g. "Fri, lunch (12–2 pm)", where a peak is 80% or more of the busiest hour. Unit tested
- [ ] Mealtimes are Breakfast, Lunch, Tea, Dinner and Supper, with the hours in section 6.9. An hour that spans two mealtimes takes the one it starts in, so 5 pm is Tea. Unit tested, including Supper past midnight
- [ ] Otherwise, 3 or more reviews mentioning queues at the same mealtime show e.g. "Reviews mention queues at lunch"
- [ ] Otherwise shows "Unknown"
- [ ] Shows when peak times were last updated
- [ ] Never described as live

## Comments

**23 December 2026: notes from ticket 03.**

- No listing has popular times (0 of 662, ticket 01), so review mentions are the only source for now. A rough keyword search found queues or crowds in 37 reviews across 14 of the 20 places, before asking for 3 that agree on a mealtime. Expect many Unknowns.

**24 December 2026: notes from ticket 08.**

- Labels are in `Topics.queues`. Of the queue mentions in the trial, 40 give no time and 26 name a mealtime, mostly Lunch (11) or Dinner (10).

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.
