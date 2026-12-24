# 28. Review screen for the owner, only on their Mac

Status: done
Blocked by: 14
Slice: 1
Spec: `.scratch/mvp/spec.md`, story 14, 6.4, 6.14
Needs from owner: None

## What to build

One command, such as `make review`, opens a screen that lists what the app could not settle by itself. For each item the owner sees the evidence, then answers, corrects or skips it. Answers are saved as corrections (ticket 14), so they survive every refresh and go live at the next deploy.

| Listed for review | Evidence shown | Answers |
|---|---|---|
| Menu that does not mention charges | The menu photo or website | Already nett, service charge, GST, or both |
| Hidden place | Why it is hidden, both postal codes if known, Google Maps link | Correct the postal code, show anyway, or keep hidden |
| Similar dish names with different prices | Both prices and their photos | Same dish and its right price, or two dishes |
| No menu found | Google Maps link and website | A link to the menu, or none |
| No cuisine | Google Maps link and dish names | 1 to 3 cuisines, or none |

## Acceptance criteria

*Reviewing*

- [x] Lists every item of the five kinds above, grouped by kind in that order, with how many are left
- [x] Answering an item saves it at once and takes it off the list. Closing the screen loses nothing. Tested
- [x] An answer can be found again, changed or undone
- [x] Confirming a menu's charges works out its nett prices and typical spend again, and removes "est." from them. Tested
- [x] Replaces `cuisine_review.yaml`, keeping any answers already in it. A cuisine is never set in two places

*Dates*

- [x] Shows when the list was last updated, when each item's data was collected, and when the owner last answered it
- [x] If the data behind an answer changes, such as a newer menu, the answer still applies, but the item is listed again as "Changed since you checked" with both dates. Tested

*Privacy*

- [x] Opens only on this Mac, at 127.0.0.1, and needs no login
- [x] The build fails if any part of the screen or its evidence is in `app/dist`. Tested
- [x] A successful refresh keeps only the photos that waiting items need, and deletes each one once its item is answered. They are never committed. Tested

## Comments

**24 December 2026: asked for by the owner.**

- **Where:** only on their Mac. Menu photos must never be on the public site, and this needs no login or online storage. It cannot be used on a phone.
- **"Track last update":** read as the dates under "Dates" above. The dates the public app shows do not change.
- **Not included:** Reviews+ ratings and dish opinions, because editing them would undermine the claim that they follow fixed rules. Opening hours, because they change at every refresh.
- **For later:** aircon answers that are Unknown, once ticket 19 shows aircon (3 of the 20 trial places). Visitors' error reports (ticket 29).
- **Known now:** 3 trial menus do not mention charges, 5 pairs of dishes have different prices, 3 places have no menu and 5 have no cuisine. Of the 200 picked places, 1 would be hidden: Sisaket Thai Food, whose postal code on Google (069148) is probably 069184 with two digits swapped.
- **Before the first full run,** decide how photos are kept, because `make refresh` deletes `data/raw/refresh` when it succeeds (`delete_run` in `nettworth/refresh.py`). Without this, the photos behind its items are gone.

**24 December 2026: notes from ticket 14.**

- Write answers as entries in `overrides.yaml`. A place can have several, each with its own date, so each answer can be one entry. A field, or a dish, can be in only one of them.
- `Overrides` checks an entry's date but does not keep it, because nothing used it yet.
- Charges: `menu.charges`. A wrong price: `nett_price` of the dish, or hide one of the two. Show anyway: `hide: false`, which is also needed after correcting an address. The `published` table keeps why each place was hidden.
- **Not covered yet:** a link to a menu for a place with none. `menu.website` has no effect without a menu.

**24 December 2026: the owner will make corrections on this screen,** not by typing in `overrides.yaml`. The five kinds of item cover only what the app could not settle. Before building, ask whether the owner also needs to look up any place and correct a mistake that the app did not notice, such as a wrong address.

**24 December 2026: built.** `make review` opens it at http://127.0.0.1:8128.

*Decided by the owner before building*

- **Any place:** the screen can also look up any place and correct its name, address, place type, cuisines, charges, dish names and nett prices, or hide it or a dish. Rarer fields are typed in `overrides.yaml`.
- **Menu links:** the next `make refresh` (or `make menus`, for trial places) reads the link for prices. If it cannot be read, the app links to it.

*How it works*

- Items are worked out from SQLite each time, never stored. An answer is an entry in `overrides.yaml` with an `item`: what was asked, the date of the data, and a `mark`, a short code made from the data the answer depends on. A different mark later means "Changed since you checked". A newer date alone does not.
- Saving writes the file, checks it and runs what `make places` runs. If anything is wrong, the old file is put back.
- While a refresh is unfinished, answers are only saved, and the refresh publishes them when it ends. A menu link given after it has started reading menus waits for the next refresh.
- "Same dish" is saved as `same_as`, not `hide`. The row is left out only while the other dish is on the menu, so a later menu that lists the dish once cannot lose it.
- Two entries can now correct the same dish, but not the same field of it.
- Photos for waiting items are copied to `data/review` as soon as the menus are read, and deleted once answered. If the owner hides a place, the photos of its other items are kept in case it is shown again.
- The page refuses requests from other websites. The build fails if the page's own address, `/review-api/`, any photo, or any field not marked Shown is in `app/dist`.

*Results*

- On the trial data it lists 17 items: 3 charges, 6 pairs of similar dishes, 3 places with no menu and 5 with no cuisine. This ticket expected 5 pairs.
- `cuisine_review.yaml` had no answers in it, so there were none to keep.
- Tried by hand in the browser on a copy of the trial data with one invented hidden place, on a desktop and at 375 px. No real answer was given.
- A code review found mistakes that the first tests had missed, now fixed and tested. The worst: choosing the first price of a pair could remove the dish from the app after a later menu.

*Not verified*

- No real `make refresh` has run with this, only invented data. See ticket 13.
- No real menu link has been read.

*Known limits*

- Correcting an address does not move the pin on the map.
- An answered item's photo is gone, so undoing the answer brings the item back without it. The screen says so.
- A price from the owner's link still says "From the place's website" in the app, even if the link is to another site.
- A linked page that shows at least 3 clear prices is read by itself. Otherwise its links are followed, as on any website.
- Promotions cannot be corrected on the screen.

**24 December 2026: a file to double-click.** The owner asked for this instead of a terminal command. `Open review screen.command`, in the project folder, runs `make review`, or opens the page if it is already running. The Terminal window it opens must stay open while the screen is used.

**24 December 2026: note from ticket 30.** Walks between trains that are in doubt are listed too, after the ride times. `nettworth/review_trains.py` (it was `review_rides.py`) handles both.

**24 December 2026: note from ticket 16.** The screen also lists train ride times set by hand, last, because the owner asked for it. They are not about a place, so `nettworth/review_rides.py` handles them, and answers go in `mrt_by_hand.yaml`. Saving one writes `app/public/data/stations.json` again. The owner has answered none yet.
