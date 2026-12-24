# 12. Show the nett menu and typical spend

Status: done
Blocked by: 10
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 4 and 5, 6.5, 6.6
Needs from owner: None

## What to build

Add nett prices and typical spend to each place.

## Acceptance criteria

- [x] Shows one nett price per dish and the charge rule used
- [x] Unclear charges show only the higher price, e.g. "$11.99 est."
- [x] The printed price, the price without charges and the exact spend figure appear nowhere in the app or its data
- [x] Shows "Menu photo posted: [month year]" or "Photo date unknown", with a warning after 12 months
- [x] No menu shows "No menu found" and a Google Maps link
- [x] Typical spend shows one $10 band, e.g. "$10–20", marked "est." where it applies, with its source label, "Prices may have changed" where it applies, or "Unknown"
- [x] Shows when the menu and spend were last updated
- [x] Browser tests cover these at 375 px

## Comments

**24 December 2026: notes from ticket 05.**

- `MenuStore.menu` in `nettworth/menu_store.py` gives each place's dishes, charges, photo date and spend. `printed`, `nett_without_charges` and `spend.exact` are internal.
- Menus can be long: James’ Quesadillas has 85 lines and Uncle Louis 61, mostly sizes of the same dish. Consider grouping sizes.
- A menu from a website has `website` set and no photo date. Show "From the place's website" with the link instead.

**24 December 2026: notes from ticket 06.**

- `Menu.promotions` holds promotions apart from `dishes`. Show them under their own heading. They are not in typical spend, and no end date is known, so do not imply they are still running.

**24 December 2026: promotions now have dates.** `Promotion` holds `dish` and `posted`. Show the month, or "date unknown".

**24 December 2026: notes from ticket 10.**

- Add fields in `publish` in `nettworth/publish.py`, using the names listed in `nettworth/public_fields.py`, and to `Place` in `app/src/places.ts`. The build fails for any name not on that list.
- Remove these words from the browser test "details from later slices are left out" as they start to appear.

**24 December 2026: notes from ticket 11.**

- `Ratings.tsx` shows how to add a section to the place page. `LONG_DATE` and `SHORT_DATE` for dates are in `app/src/dates.ts`.
- Limit CSS for plain tags such as `summary` to `article`. The map's own controls use them too.

**24 December 2026: built and tested.** No AI calls or Apify credit were needed.

- **Results:** 17 of the 20 trial places show a menu and a typical spend. nesuto, ICE&TIME and Ri Ri Cha show "No menu found" and "Unknown". Bar-Roque Grill, Upward Taproom and The Wired Monkey are marked "est.".
- **Where it is:** typical spend is near the top of the place page. The menu is last, because it can have over 200 prices. Each kind of dish opens by itself: mains start open or, with none, the longest kind. The list of places does not show spend yet; that is left to tickets 18 and 27.
- **Sizes are grouped:** "Laksa (Small)" and "Laksa (Large)" are shown together. This is only how they are displayed. The data file has one entry a price.
- **"No menu found" is different from "Unknown".** Unknown means `make menus` was never run for the place. `make places`, `make build` and `make deploy` then name it under "NEEDS ATTENTION".
- **"Last updated" is how old the source is, not when the command ran.** A menu from photos has the date the photos were collected, 23 December. A menu from a website has the date its pages were last opened, 24 December. Spend from Google's range would have the listing's date.
- **Review found a date bug, now fixed.** If a website stopped answering, `make menus` kept its old menu but dated it that day, so the app would have said "read on" a day it was not read. Each page now stores when it was last opened (`opened` in the `menu_pages` table), and a menu is as old as its oldest page. Stored pages were given 24 December, the date of their saved menus.
- **Checked with the real data** in both engines at 375 px: every stored price is shown, and no place scrolls sideways.
- **Seen only with invented places:** the 12-month warning, "Photo date unknown", "Prices may have changed" and spend from Google. No trial place has any of them.
- **Some prices were listed twice.** Solved below.

**24 December 2026: charges, descriptions, joined names and disagreeing photos. Asked for by the owner after trying the app.** All menus were read again: 295 photos and 43 website pages, plus up to 2 calls a place to join names.

- **Service charge and GST are now told apart.** Before, a menu that said only one of them is extra had both added. Service charge only is × 1.10, and GST only is × 1.09. No trial place says only one, so its label changed nowhere, and this is tested only with invented menus.
- **Perhaps too high: "Charges estimated".** IRAS lets a food place show prices before GST only if it has a service charge and says so. A menu that mentions no charges should therefore already include GST, yet the app adds 19.9% to be safe. It applies to Bar-Roque Grill, Upward Taproom and The Wired Monkey. This is the owner's rule, so it was left alone.
- **Descriptions** show at 11 places, in the AI's own words, 12 words at most. If every size has the same one, it shows once.
- **Names are joined** by Sonnet, which sees names only. James' Quesadillas went from 215 prices to 91, Rojak from 42 to 20, and Tian Tian from 31 to 26. Every join was read through and none looked wrong. A pair with different prices is never joined, and `make menus` lists it: there are 5.
- **One look at the names is not reliable.** At James', one run in three missed all the "Set" versions, so the AI looks again at what is left.
- **Photos that disagree on a price now use the price most of them show,** then the photo with more prices, then the newest. The owner chose this. Before, a blurred newest photo gave $8.80 for a dish at Gong He Guan that two clear photos show at $8.60. Websites still use the newest page.
- **One price is probably still wrong:** Taro Mochi Tart at Petite Krumbs shows $1.70, from a distant photo. An older one says $2.70. They tie, so the newest wins.
- **A lost dish, now fixed:** "Char Siew/Roasted Pork" (either) and "Char Siew + Roasted Pork" (both) at Uncle Louis counted as one dish, which hid 6 prices.
- **Typical spend changed band at one place:** Bar-Roque Grill went from $50–60 to $40–50, because its tarte flambées ($20–24) are now read as mains.
- **Evaluation:** every test with a pass mark passed. Real menu photos only just did: 90.4% agreement between Sonnet and Opus against a mark of 90%, down from 91.3% before descriptions were asked for. Where both named a dish alike, 99.1% had the same price (99.8% before). Websites had 98.7% (99.1% before). It is not known whether asking for descriptions caused the drop or it is chance. Check this score again before the menu prompt changes.

**24 December 2026: tied prices, and the default for charges. Both decided by the owner.**

- **Menus that mention no charges keep both added,** marked "est.", because places more often than not charge both.
- **Tied prices now go to the photo with the better record:** the one with the smallest share of its prices outvoted by other photos. The app does not measure how clear a photo is, and the number of prices in it did not settle Taro Mochi Tart, where both photos show 4. It is now $2.70, which the older photo shows clearly. It was the only price that changed. Ties happen only at Petite Krumbs, for 5 dishes.
- **This exposed a wrong join.** Once both cost $2.70, "Taro Mochi Tart" was joined to "Taro Mochi Egg Tart", but one photo shows a sign for each. The instructions to the AI are now stricter, and kept them apart in 5 runs of 5.
- **The cost:** "Black Bean" and "Corn & Black Bean" are no longer joined at James', so 8 prices are listed twice there (99 in all, up from 91). Hiding a real dish is worse than listing one twice.
- `make eval` was not run again: it tests how photos and pages are read, and neither change affects that.

**24 December 2026: likely misreadings are joined. Asked for by the owner.** Sonnet now also joins a name that makes no sense but looks like another. "Lemon Mode Tart" and "Lemon Mochi Tart" at Petite Krumbs were joined in 6 test runs of 6, and in only some runs before. No price changed.

- **Joins still vary a little between runs.** This time Uncle Louis' "Roasted Chicken Rice" was also joined to "Roasted/Steamed Chicken Rice" in all 3 sizes. The prices match and the second name covers both, so it was left. In the test run it was not joined.
- Answers are stored, so joins change only when a menu's dish names, the instructions or the model change.
