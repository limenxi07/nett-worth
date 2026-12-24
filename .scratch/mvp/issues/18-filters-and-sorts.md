# 18. Filter, sort and search places

Status: ready-for-agent
Blocked by: 11, 12, 17
Slice: 2
Spec: `.scratch/mvp/spec.md`, story 10, 6.6, 6.12
Needs from owner: None

## What to build

Build one shared filtering, sorting and travel-time module and its interface. The MCP connector will use the same module.

## Acceptance criteria

- [ ] Filters by cuisine, place type, highest spend band, maximum travel time, minimum rating and open now
- [ ] The cuisine filter lists Coffee, Matcha, Desserts and Drinks (alcohol) first, then every cuisine at least one place has, most common first
- [ ] Cuisine and place type allow several choices; a place matching any of them is shown
- [ ] Filters combine and the count updates without reloading
- [ ] Sorts by travel time, rating or price, with missing values last and equal ratings ordered by counted reviews
- [ ] Price sorts by spend band, because the exact figure is internal; places in the same band are ordered by travel time
- [ ] Places with an unknown value are hidden when that filter is on, and the app says how many
- [ ] Search finds places by name or dish
- [ ] The map and list always match, except while a group pin is tapped, when the list shows only that group (ticket 13)
- [ ] The module has no browser dependencies, so the connector can use it
- [ ] Aircon, CDC and date-night filters are not shown yet

## Comments

**24 December 2026: notes from ticket 11.** The rating is `reviews_plus.rating` and its count is `reviews_plus.counted`. The rating is null for "Not enough data", and `reviews_plus` itself is null for "Unknown". Dish names to search are in `order_this` and `maybe_skip`.

**24 December 2026: notes from ticket 12.** The spend band is `spend.band`, such as "Under $10", "$10–20" or "$100+". It is null for Unknown, and `spend` itself is null if nobody looked for a menu. Bands do not sort correctly as text. All dish names are in `menu.dishes`.

**24 December 2026: notes from ticket 13.** Menus are still in `places.json`, because searching by dish needs them. It is over 200 KB for 20 places. Measure it after the first full run before deciding whether to split it.

**24 December 2026: an unknown cuisine is not shown (ticket 13).** The cuisine filter still hides those places and says how many.

**24 December 2026: notes from ticket 17.** Travel time is in `app/src/travel.ts`, which has no browser dependency: `journey(place, start, table)` gives `minutes`, `rough` and `route`. `App.tsx` works all of them out in `journeys`, and already sorts the list by them. The map must keep getting `places` in one order, because it is drawn again if that list changes. A journey always has a time, so the travel filter has no Unknown.
