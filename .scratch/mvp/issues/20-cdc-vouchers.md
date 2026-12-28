# 20. Show and filter by CDC vouchers

Status: done
Blocked by: 13, 18
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 8 and 10, 6.8
Needs from owner: None

**Remind the owner before starting:** on 24 December 2026 they asked to handle checking for CDC vouchers separately, and to be reminded here. Agree how it should be checked before building.

## What to build

Match places to the official CDC voucher list and use recent reviews as a second source. The review labels are already stored by `make refresh` (ticket 13).

## Acceptance criteria

- [x] The GoWhere terms are checked and recorded first; if reuse is not allowed, stop and ask the owner
- [x] Matches need the same postal code and at least 85% name similarity, and the same unit number where both have one. If the unit number is the same, 70% is enough, or one name containing the other (changed by the owner on 28 December 2026). Unit tested
- [x] Shows "On official list" with the date checked, then "Reviews say yes" or "Reviews say no" with count and latest date, then "Not found on official list"
- [x] Only reviews from the last 12 months count, and disagreement gives "Not found on official list"
- [x] Never says "Not accepted" because of a missing match
- [x] The filter includes "On official list" and "Reviews say yes", each keeping its label
- [x] The list is updated by `make refresh`

## Comments

**24 December 2026: notes from ticket 08.**

- Only 1 of 956 trial reviews mentions CDC vouchers, so nearly every answer will come from the official list. Labels are in `Topics.vouchers`.

**24 December 2026: notes from ticket 13.** `make refresh` stores the location of each place's postal code in SQLite (`PostalCodeStore` in `nettworth/postal_codes.py`), and labels voucher mentions for all places.

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**24 December 2026: notes from ticket 18.** To add a filter: put it in `Query` and `EVERYTHING` in `app/src/find.ts`, give its answer in `answersTo` (yes, no or "unknown"), and add its control to `Filters.tsx`. The count on the button follows by itself. A browser test, "filters that need later slices are not offered", checks that this filter is absent: change it.

**28 December 2026: notes from ticket 19.** `nettworth/private_fields.py` fails the build if a file in the repository has a field named `photo`, `photos`, `text` or similar. Aircon uses `review_count` and `photo_count`.

**28 December 2026: what the official list's terms allow.** Nothing is built yet. This is a plain reading, not legal advice. All sources were read on 28 December 2026.

In short: the terms are unclear about the list itself. As a general rule they forbid republishing it without written consent from GovTech. One clause opens downloadable datasets to anyone, but the page does not offer the list as a download. No official open dataset was found.

| Source | What it says |
|---|---|
| Merchant list: https://www.gowhere.gov.sg/cdcvouchers | Run by GovTech with the People's Association. Showed "Updated as of 28 Dec 2026". No download button, link or licence notice |
| Its Terms of Use (footer button on that page; dated 29 March 2022) | See the clauses below |
| https://www.gowhere.gov.sg/robots.txt | `User-agent: *` with no rules, so nothing is disallowed. This is not permission to republish |
| https://data.gov.sg/open-data-licence (version 1.0) | Allows any use, with a notice naming the source, access date and licence. Covers only datasets offered under it |
| https://data.gov.sg/datasets, searched for "cdc voucher" and "gowhere" | No merchant list. The one result for "cdc voucher" is about hospital admissions. The "gowhere" results seen were unrelated statistics; only the first of 113 were looked at |
| https://vouchers.cdc.gov.sg/terms-of-use/ (29 May 2026) | A different site, run by the People's Association. It forbids robots and copying without written permission, so do not scrape it either |

The clauses that matter in the GoWhere terms:

- **2.2** allows viewing, downloading and printing for personal, internal and non-commercial use. Publishing or redistributing any part needs GovTech's prior written consent. A public app is publishing, even if it earns nothing.
- **2.3** puts "the JSON file or any other format containing the dataset information that is made available for download" under the Singapore Open Data Licence instead. That would allow this app. But the page offers no such file. Its own code loads the list from an unadvertised address, and it is not clear that this counts as "made available for download". That file was not fetched directly, though opening the page makes the browser load it.
- **2.3.6** says that if GovTech stops offering the dataset, its information should no longer be used.
- **6.2** forbids linking to the site without consent, so even a "check the official list" link needs to be asked about.

Other people's apps and GitHub projects reuse the list. That is not permission.

**What the list gives,** seen with a few ordinary searches in a browser, with nothing downloaded or saved:

- 25,719 hawkers and heartland merchants, with supermarkets listed separately. Each has a name, a street address, usually a unit number, a postal code and a voucher type. Some are also marked for budget meals.
- Coverage of the 20 trial places, from 8 searches. Four of the 5 Maxwell Food Centre stalls are listed: Lao Ban Soya Beancurd, Uncle Louis, Rojak Popiah & Cockle, and Ah Zhong. Tian Tian is not found. Only 4 merchants were found for 7 Maxwell Road (Amoy Street Food Centre), none of them ours. Nothing was found on Craig Road or Club Street, where 4 of our restaurants, cafes and bars are. The other 8 places were not searched for. So expect it to help mostly with hawker stalls.
- The site's own search is not reliable for this: searching for the postal code 069184 found nothing, though 69 merchants matched the street name.

**For whoever builds the matching:**

- Ignore the food centre's name and any unit number inside a name. Without that, two true matches fail the 85% rule on a rough test: Uncle Louis (76%, because ours ends in "Maxwell Food Centre") and Rojak (78%, because ours ends in "(#01-56)").
- Some names on the list are only a unit number, such as "#01-02", so they can never match by name.
- Some postal codes on the list are wrong. One stall at 1 Kadayanallur Street has S363202 instead of S069184. The rule will miss these, which is why a missing match must never read as "Not accepted".
- Vouchers cannot buy alcohol, by the scheme's merchant terms (https://vouchers.cdc.gov.sg/merchants/terms-and-conditions/, clause 3a), so a listed bar would need care.

**Waiting for the owner.** The choices:

1. Ask GovTech in writing whether clause 2.3 covers the merchant list, and whether the app may link to it. Recommended. Build this ticket only after a yes.
2. Look places up by hand on the site and record the answers. This avoids automated fetching, but showing the answers publicly still falls under clause 2.2, so the same question remains.
3. Use only what does not come from the list: reviews, and decals the owner has seen at a stall. No permission is needed for this source, but only 1 of 956 trial reviews mentions vouchers, so most places would show nothing. The labels "On official list" and "Not found on official list" would go, and the spec would change.
4. Leave CDC vouchers out of the first version.

Tickets 22 and 27 are blocked by this one. If the owner chooses to wait for a reply, decide whether those may go ahead without it.

**28 December 2026: the owner's answer.** GovTech has given the owner permission to use its official tool, and the owner wants CDC vouchers in the first version. So the list is the source, and none of the four choices above is needed. This was taken to cover fetching the list, showing the result in the public app and linking to the site.

**28 December 2026: built.** The rules are in `nettworth/cdc_vouchers.py`, and `nettworth/merchant_list.py` fetches and stores the list (`make vouchers`, and every `make refresh`). No Apify credit or AI calls were used.

Results:

- 5 of the 20 trial places are "On official list": Lao Ban Soya Beancurd, Uncle Louis, Rojak Popiah & Cockle, Ah Zhong and Petite Krumbs. The other 15 are "Not found on official list". None shows an answer from reviews.
- On all 662 stored listings the rules find 89 matches. All were checked by eye, and none is wrong.
- Correction to the note on terms above: the list has 76 merchants at 7 Maxwell Road, not 4. The site's own search missed them.

Surprises:

- Tian Tian (#01-10/11) and Ah Tai (#01-07) have names that are 89% alike and the same postal code. Only the unit number tells them apart.
- 33 pairs of a listing and a merchant share a postal code and unit number, but their names are under 85% alike. About 25 look like the same business, such as "Grandma Ban Mian" and "GRANDMA BAN MEE". They say "Not found on official list". The owner could settle these on the review screen, if that is wanted.

Decisions:

- The filter is one checkbox, "CDC vouchers". While it is on, each place in the list shows which answer it has.
- With the filter on, "Not found on official list" counts as unknown, so those places are in the "hidden, because something you filter by is unknown" count. "Reviews say no" is a no.
- "Not found on official list" adds that the place may still take them. Every answer links to CDC Vouchers GoWhere.
- If the list cannot be fetched, is empty, or has under half the merchants of the last one, the last one is kept. The app shows the day it was fetched, and `make refresh` prints "NEEDS ATTENTION" but does not stop.
- If the list was never fetched, the app shows "Unknown", even if reviews mention vouchers.
- If the owner corrects the answer, the reviews behind the old one are dropped.

Known limits:

- A wrong postal code in the list means a missed match.
- Where either side has no unit number, only the postal code and name decide. "Ye Ji Cooked Food" would match "AN JI COOKED FOOD" (88%).
- A letter after a unit number is ignored, so #02-57A matches #02-57B if the names are alike too.
- Vouchers cannot buy alcohol. The app does not say so. No trial place on the list is a bar.

Not verified: the fetch inside a real `make refresh`, because only the owner starts that. It is tested with an invented list, and `make vouchers`, which uses the same code, was run on the real one.

**28 December 2026: a gentler name rule for the same unit number.** The owner asked why so many matches were missed, and whether map location could help. The figures above are from before this change.

- Map location was tried on all 662 listings, and not built. Within 150 m it adds 1 match, "Good Day", whose postal code differs between the sources. The missed ones already share a postal code and unit number, and 24,764 of the 25,719 merchants share their exact coordinates with another.
- The names are the cause: one side often has extra words. So the owner agreed that, where the postal code and unit number both match, 70% is enough, or one name containing the other.
- This finds 22 more, 111 in all. By their names, all 22 look like the same business. The other 11 are still "Not found": some look like a new tenant ("Soon Lee Vegetarian" and "SOON LEE YOU TIAO"), and some are named only in Chinese by Google. None of the 20 trial places changed.
- Risk: a new stall in the same unit, selling similar food under a similar name, would be called "On official list". Of 62,805 random pairs of different stalls at one postal code, 173 have names this alike.
- The rule was chosen by looking at these 33 pairs, so it may do a little worse on new places.
