# 18. Filter, sort and search places

Status: done
Blocked by: 11, 12, 17
Slice: 2
Spec: `.scratch/mvp/spec.md`, story 10, 6.6, 6.12
Needs from owner: None

## What to build

Build one shared filtering, sorting and travel-time module and its interface. The MCP connector will use the same module.

## Acceptance criteria

- [x] Filters by cuisine, place type, highest spend band, maximum travel time, minimum rating and open now
- [x] The cuisine filter lists Coffee, Matcha, Desserts and Drinks (alcohol) first, then every cuisine at least one place has, most common first
- [x] Cuisine and place type allow several choices; a place matching any of them is shown
- [x] Filters combine and the count updates without reloading
- [x] Sorts by travel time, rating or price, with missing values last and equal ratings ordered by counted reviews
- [x] Price sorts by spend band, because the exact figure is internal; places in the same band are ordered by travel time
- [x] Places with an unknown value are hidden when that filter is on, and the app says how many
- [x] Search finds places by name or dish
- [x] The map and list always match, except while a group pin is tapped, when the list shows only that group (ticket 13)
- [x] The module has no browser dependencies, so the connector can use it
- [x] Aircon, CDC and date-night filters are not shown yet

## Comments

**24 December 2026: notes from ticket 11.** The rating is `reviews_plus.rating` and its count is `reviews_plus.counted`. The rating is null for "Not enough data", and `reviews_plus` itself is null for "Unknown". Dish names to search are in `order_this` and `maybe_skip`.

**24 December 2026: notes from ticket 12.** The spend band is `spend.band`, such as "Under $10", "$10–20" or "$100+". It is null for Unknown, and `spend` itself is null if nobody looked for a menu. Bands do not sort correctly as text. All dish names are in `menu.dishes`.

**24 December 2026: notes from ticket 13.** Menus are still in `places.json`, because searching by dish needs them. It is over 200 KB for 20 places. Measure it after the first full run before deciding whether to split it.

**24 December 2026: an unknown cuisine is not shown (ticket 13).** The cuisine filter still hides those places and says how many.

**24 December 2026: notes from ticket 17.** Travel time is in `app/src/travel.ts`, which has no browser dependency: `journey(place, start, table)` gives `minutes`, `rough` and `route`. `App.tsx` works all of them out in `journeys`, and already sorts the list by them. The map must keep getting `places` in one order, because it is drawn again if that list changes. A journey always has a time, so the travel filter has no Unknown.

**24 December 2026: built and tested.**

- **How it works:** `findPlaces` in `app/src/find.ts` takes the places, their journeys, a query and the time. It gives back the places that match, in order, and how many are hidden as unknown. `Filters.tsx` has the search box and the filters. Every change applies at once.
- **Unknown:** each filter answers yes, no or unknown. One "no" rules a place out. With no "no" but an "unknown", it is hidden and counted, once.
- **Speed:** with 200 places in Chrome slowed down 6 times, each letter typed took at most 68 ms to show. Not measured on a real phone.

Decisions the spec left open, for the owner to confirm:

- **The list now shows Reviews+ and spend for each place,** because sorting by them means little otherwise. Tickets 11 and 12 left this to here. The list does not say where a spend band came from; the place page does.
- **"Highest typical spend" says "Under $20",** which means the bands up to "$10–20". A figure of exactly $20 is in the next band, so this is exact.
- **Choosing only categories, such as Coffee, never hides a place as unknown,** because categories are always known. Choosing a cuisine does.
- **"Not enough data" counts as unknown** for the lowest rating.
- **Search** covers the place's name, its menu, promotions, "Order this" and "Maybe skip". Every word must be in one name. It ignores accents and apostrophes, and finds a plural's singular.
- **A new search or filter ends a tapped group,** because its pin may then stand for other places. Sorting does not, nor does a place closing as time passes.
- **The open place keeps its pin** even if a filter hides it.

Review: two reviews found four faults, all fixed and three tested. Going back to a place with the filters open froze the page. "Burritos" found nothing where "burrito" did. A tapped group ended when a place elsewhere closed. The fourth, not tested on an iPhone, is that the sort menu's text was small enough for iPhones to zoom in. Before the reviews, Safari drew the menus only about 22 pixels tall; they are now 44, and tested.

Known limits:

- Search does not forgive spelling mistakes, and does not match simplified with traditional Chinese, or "SC" with "S.C.".
- The list does not say which dish matched a search.
- Filters are forgotten when the page is reloaded. The spec does not ask for more.

**24 December 2026: a test from ticket 16 can fail by chance.** `test_whatever_was_answered_before_onemap_failed_is_kept` failed once while three test suites ran together, then passed 20 times out of 20 alone. It expects one particular ride to be asked for second, but on a busy computer another can be. The test is at fault, not the app. Not changed here.
