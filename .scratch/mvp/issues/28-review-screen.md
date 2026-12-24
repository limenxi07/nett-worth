# 28. Review screen for the owner, only on their Mac

Status: ready-for-agent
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

- [ ] Lists every item of the five kinds above, grouped by kind in that order, with how many are left
- [ ] Answering an item saves it at once and takes it off the list. Closing the screen loses nothing. Tested
- [ ] An answer can be found again, changed or undone
- [ ] Confirming a menu's charges works out its nett prices and typical spend again, and removes "est." from them. Tested
- [ ] Replaces `cuisine_review.yaml`, keeping any answers already in it. A cuisine is never set in two places

*Dates*

- [ ] Shows when the list was last updated, when each item's data was collected, and when the owner last answered it
- [ ] If the data behind an answer changes, such as a newer menu, the answer still applies, but the item is listed again as "Changed since you checked" with both dates. Tested

*Privacy*

- [ ] Opens only on this Mac, at 127.0.0.1, and needs no login
- [ ] The build fails if any part of the screen or its evidence is in `app/dist`. Tested
- [ ] A successful refresh keeps only the photos that waiting items need, and deletes each one once its item is answered. They are never committed. Tested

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
