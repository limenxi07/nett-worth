# 11. Show Reviews+ and dishes on the place page

Status: done
Blocked by: 10
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 2 and 3
Needs from owner: None

## What to build

Add the stricter rating and dish lists to each place.

## Acceptance criteria

- [x] Shows Reviews+ to one decimal place with the count and date range, or "Not enough data"
- [x] Shows "Freebies for reviews" where it applies, with no count
- [x] Exclusion tallies appear nowhere in the app or its data
- [x] A short "How Reviews+ works" note explains which reviews are left out, and that a dish needs at least 3 reviewers to be listed
- [x] Shows "Order this" and "Maybe skip" as dish names only, or nothing if no dish qualifies (changed by the owner on 24 December 2026; it was "Not enough dish mentions")
- [x] Dish mention counts appear nowhere in the app or its data
- [x] Shows when the ratings were last updated
- [x] Browser tests cover these at 375 px

## Comments

**24 December 2026: notes from ticket 07.**

- `choose_dishes` in `nettworth/dishes.py` gives the names to show. Both lists empty means "Not enough dish mentions". Show nothing for one empty list.
- `make dishes` also says "Unknown" for a place whose reviews were never labelled or read.

**24 December 2026: neutral mentions and repeated names (ticket 07).**

- Before `choose_dishes`, pass a place's opinions through `rename` with `DishStore.names`, as `find_dishes` does. Otherwise repeated dishes come back.
- The "How Reviews+ works" note should say that a dish needs at least 3 reviewers with a clear opinion.

**24 December 2026: notes from ticket 10.**

- Add fields in `publish` in `nettworth/publish.py`, using the names listed in `nettworth/public_fields.py`, and to `Place` in `app/src/places.ts`. The build fails for any name not on that list.
- Remove these words from the browser test "details from later slices are left out" as they start to appear.

**24 December 2026: built and tested.** No AI calls were needed.

- **Results:** all 20 trial places have a rating, from 3.4 (Tian Tian) to 4.9 (Bar-Roque Grill and Upward Taproom). 19 have at least one dish listed. Bar-Roque Grill has "Not enough dish mentions".
- **"Last updated" is the date the reviews were collected,** not the date they were labelled or published, because that is how old the opinions are. It was not stored, so `make reviews` now saves it for each place in a new table, `reviews_collected`. The 20 trial places were given 23 December 2026 by hand, the date of their raw files.
- **Unknown is different from not enough.** A place whose reviews were never collected or labelled shows "Unknown" for Reviews+. One whose counted reviews were never read for dishes shows "Unknown" for dishes. `make places` prints how many of each there are. Both are 0 now.
- **Two reviews found one gap, now fixed.** If a step was skipped, `make places` could say "Not enough dish mentions" about reviews nobody had read, or show old results with the new date. A new table, `dishes_read`, records which reviews were read for dishes, and dishes are "Unknown" if none is listed and some were not read. `make places` also prints how many reviews have no label or were not read for dishes. The table was filled in for the trial places after checking, by their stored hashes, that every counted review had been read.
- With "Not enough data", the app does not show how many reviews counted, because story 2 says "no number". The count is still in the data file, as section 6.14 allows.
- **Shown on the place page only.** Showing the rating in the list is left to tickets 18 and 27.
- **Not seen with real data:** no trial place has a freebie review, "Not enough data" or "Unknown", so those are tested only with invented places.
- **Some dish names are broad,** such as "Pizza" and "Pasta" at Fortuna, and "Coffee" beside "Black Coffee" at The Wired Monkey. James' Quesadillas has "Pulled Pork Quesadilla" under "Order this" and plain "Quesadilla" under "Maybe skip". The rules allow this, and nothing was changed.
- **An older browser test sometimes fails, and was left alone.** "zooming until a group splits shows every place again" failed in the Safari engine under load: 3 of 35 runs on `main` before this ticket, and 2 of 35 with it. With fewer tests at once, both passed 15 of 15. The tap on the group pin seems to be lost, perhaps because the test waits a fixed 400 ms for each zoom. The cause is not confirmed.

**24 December 2026: two changes after the owner tried it.**

- **"Not enough dish mentions" is no longer shown.** If no dish qualifies, the place page says nothing about dishes. "Dishes to order or skip: Unknown" stays, because it means some reviews were not read for dishes. `make dishes` still prints the old words, for checking.
- **The failing map test had found a real bug, now fixed.** Touching a pin while the map was zooming stopped the zoom, which redrew every pin. The pin being touched was gone before its click arrived, so the tap did nothing.
  - The first fix kept pins that had not changed. It went live but was not enough: with the real places, the Safari engine still lost 32 of 47 taps made mid-zoom, because stopping a zoom nearly always changes the groups. The test uses places at one spot, so it missed this.
  - Now the map waits until a tap is over before it redraws. With the real places, 0 of 94 taps were lost across both engines.
  - A new test taps a pin mid-zoom. It failed 5 of 5 times in Safari before any fix.
- The older zoom tests waited 400 ms, but a zoom takes 500 ms. They now ask for reduced motion, which makes the map zoom at once, so they need no waits.
- **Places left "Unknown" are now flagged by name.** `make places`, `make build` and `make deploy` print "NEEDS ATTENTION" with the places and the command to run, if Reviews+ or dishes are Unknown. It is a warning and does not stop a deploy. `CLAUDE.md` says to tell the owner. `make places` also names the places with unlabelled or unread reviews. All are 0 now.
