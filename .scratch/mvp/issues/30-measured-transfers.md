# 30. Use walks between trains that people have timed

Status: done
Blocked by: 16
Slice: 2
Spec: `.scratch/mvp/spec.md`, section 6.11
Needs from owner: answer the 11 walks in `make review`

## What to build

Find a reliable or open source for how long it takes to change trains, and use it in the router. Anything that still needs the owner's judgement goes in the review screen.

## Acceptance criteria

- [x] Every change of trains uses a published time where there is one, for each pair of lines and direction, with its source recorded
- [x] Walks with no published time, or where OneMap differs by over 2 minutes, are listed in `make review` with the reason. Answers win, go into the app's table and can be undone. Tested
- [ ] At least 98% of 200 new pairs are within 5 minutes of OneMap's fastest. **Failed: 194 of 200 (97%). The owner chose to put it live anyway**

## Comments

**24 December 2026: built. The accuracy check failed, so the owner was asked, and chose to put it live at 97%.** The target stays 98%.

- **Source:** a public spreadsheet of walks timed on foot, in seconds, by direction, first shared on Reddit. Copied from `Vorld/singapore-gtfs`, which updated its station codes. It covers every interchange, including HarbourFront (about 2 minutes) and Sengkang (under 2), which were guesses before. Links are at the top of `mrt_transfers.yaml`.
- **How far to trust it:** the Reddit post could not be opened, so the walking pace, the number of tries and the date are unknown. A 2017 newspaper test took 6 min 47 s at a relaxed pace at Tampines; the spreadsheet has 6 min 20 s. No other source was found for Marina Bay, Expo, Chinatown, Outram Park or Caldecott.
- **Licence:** the spreadsheet states none. The times are credited. Worth a thought before the repository is made public (ticket 29).
- **Also looked at:** `railrailrail` has totals per station that include a fixed wait, less detailed than the above. LTA added a train timetable to DataMall in August 2026, which needs a key; not looked at.
- **The score:** 194 of 200 pairs drawn once after the change (162 against OneMap's own answers alone). On those same pairs the old walks get 195, so they would have failed too: this draw is harder than the last. On 550 practice pairs it is 540 (98.2%), and was 543. 5 of the 6 misses change trains where the spreadsheet and OneMap disagree by over 2 minutes, 3 of them at Marina Bay between the Circle and Thomson-East Coast lines (220 seconds against about 521).
- **Tried on the same pairs, only to understand the misses:** OneMap's walk at just the 7 disputed changes gives 196 of 200. The pairs had been seen by then, so this is not a fair score.
- **What changes in the app:** 303 of 33,672 journeys move by over 5 minutes, at most 9 minutes quicker or 4 slower.
- **In the review screen:** 7 disputed walks, and 4 between trains of one line that go different ways, which nobody has published. The owner has answered none.
- **File formats:** `mrt_by_hand.yaml` now has the same form as `mrt_transfers.yaml`. The transfer settings in `mrt.yaml` are gone.
- **Still unverified:** the waits come from OneMap's waits after a change, which may include some time for changing. If so, changes are now slightly too long.
