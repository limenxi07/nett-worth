# 12. Show the nett menu and typical spend

Status: ready-for-agent
Blocked by: 10
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 4 and 5, 6.5, 6.6
Needs from owner: None

## What to build

Add nett prices and typical spend to each place.

## Acceptance criteria

- [ ] Shows one nett price per dish and the charge rule used
- [ ] Unclear charges show only the higher price, e.g. "$11.99 est."
- [ ] The printed price, the price without charges and the exact spend figure appear nowhere in the app or its data
- [ ] Shows "Menu photo posted: [month year]" or "Photo date unknown", with a warning after 12 months
- [ ] No menu shows "No menu found" and a Google Maps link
- [ ] Typical spend shows one $10 band, e.g. "$10–20", marked "est." where it applies, with its source label, "Prices may have changed" where it applies, or "Unknown"
- [ ] Shows when the menu and spend were last updated
- [ ] Browser tests cover these at 375 px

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
