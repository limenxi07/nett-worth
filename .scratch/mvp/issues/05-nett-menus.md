# 05. Read menus and calculate nett prices and typical spend

Status: done
Blocked by: 02
Slice: 0
Spec: `.scratch/mvp/spec.md`, stories 4 and 5, 6.5, 6.6, 6.12 (place type)
Needs from owner: None

## What to build

Choose the best menu photos, read dishes and prices, apply the charge rules and calculate typical spend for the trial places. Place type is worked out here because the charge rules depend on it.

## Acceptance criteria

- [x] Uses the newest photo with at least 3 priced items, plus other photos posted within 90 days of it; undated photos only when no dated one qualifies
- [x] If a dish appears twice, the newest price is used
- [x] Each dish is stored as Main, Side, Drink, Dessert or Other, and marked if it is a coffee, matcha, dessert or alcoholic drink (ticket 10 needs this for categories)
- [x] Place type is exactly one of Hawker, Bar, Cafe or Restaurant, using the first rule in section 6.12 that fits. Unit tested
- [x] Every row of the charges table in section 6.5 is unit tested; a $10.00 "++" dish gives $11.99
- [x] Each dish has one nett price. The printed price is stored as internal
- [x] A place that is not Hawker, with nothing readable about charges, stores both × 1.00 and × 1.199, and uses × 1.199 marked "est.": a $10.00 dish gives "$11.99 est.". A Hawker place with no charges mentioned is "Assumed nett"
- [x] Typical spend is the average main plus the average drink for a Restaurant, and the average main alone elsewhere, from nett prices, and needs at least 3 priced mains (changed by the owner on 24 December)
- [x] The fallbacks in section 6.6 apply in order: average of at least 3 food items; two average drinks (at least 3 drinks, no food prices); food alone, labelled "From menu, no drink prices"; the middle of Google's range, labelled "From Google, charges unknown"; otherwise Unknown. Each is unit tested
- [x] The result is one $10 band, from "Under $10" to "$100+", and the exact figure is stored as internal. A boundary goes in the higher band, so $20.00 is "$20–30". Unit tested at the boundaries
- [x] The band is marked "est." if any price used is an estimate
- [x] "Prices may have changed" is set when the menu figure before charges is more than $5 outside Google's range, where a Google range is available
- [x] Prints menus for the trial places and how many of the 20 are readable
- [x] A place with no readable menu photo uses the menu on its own website, if it has one (added by the owner on 24 December)

## Comments

**23 December 2026: notes from ticket 03.**

- **`ask` in `nettworth/ai.py` takes text only.** Photos need adding there: base64 through `--input-format stream-json`, as noted in ticket 03.
- `load_reviews` in `nettworth/raw.py` gives each review with its photos and dates. Images are in `data/raw/photos/<photo_id>.jpg`.
- **The Google price fallback has no data yet.** None of the 20 trial places has a price range (ticket 01), so the "From Google" step needs Apify or will give Unknown.
- About 51 reviews in 15 of the 20 places mention a dollar price, by a rough keyword search. The spec does not use these.
- 8 AI calls at once worked without errors. Follow `_label` in `nettworth/rate.py`: save after each group, so a stop loses little.

**24 December 2026: built and run for real. Ticket done.** 11 of the 20 places have a readable menu, against the 10 that slice 0 needs. `make menus` made 295 AI calls, one per photo. A second run made none.

| Group | Readable |
|---|---|
| Hawker stalls | 8 of 8 |
| Cafes | 2 of 6 (The Wired Monkey, Gong He Guan) |
| Bars | 1 of 1 (Upward Taproom) |
| Restaurants | 0 of 5 |

- **Restaurants are the gap.** Customers photograph their food there, not the menu. If 200 places behave the same, all 60 stalls but only about 35 of the 140 others would have a menu, so under half overall. This is a rough guess from 12 places. With no Google price ranges either, the other 9 trial places show spend as "Unknown".
- **Reading errors seen**, by comparing 8 photos with the AI's answers by eye. Accuracy was not measured; that is ticket 06.
  - Prices can shift a row on tilted boards, or where the board's own labels are out of line (Uncle Louis's bean sprouts, liver and egg).
  - Tiny blurred digits are sometimes guessed: Gong He Guan's Original Gui Ling Gao was read as $4.80 in the newest photo, but is $8.60 in a clear older one. "Newest price wins" then keeps the wrong one.
  - One beer price was read as $16 instead of $18.
  - The same dish worded differently in two photos is listed twice, such as "Soyabeancurd" and "Soyabean Curd".
- **Prompt changes after a first try on 33 photos:** match prices to rows, leave out the unreadable far side of angled photos, and do not count sharing portions as mains.
- **Sizes affect typical spend (open question for the owner).** Every size counts as its own main, so a stall listing $5/$8/$10/$12/$15 for each dish has a median of $10. Counting only each dish's smallest size would move Ah Zhong from "$10–20" to "Under $10", and Upward Taproom from "$40–50" to "$30–40". No other band would change.

Decisions the spec left open:

- **Other** holds add-ons, sauces, things to take home and portions for two or more people. It is not counted as food in typical spend, so an "Extra shot" does not stop a coffee stand counting as drinks only.
- With 1 or 2 food prices, the two-drinks rule does not apply, because the spec says "no food prices".
- A charge stated on any photo used applies to the whole menu, newest first. Dishes are never read from receipts, but a receipt's service charge line can set the charges.
- Two names with the same words in any order are the same dish.
- "Espresso bar" is a Cafe. "Bar & grill", "Oyster bar restaurant" and "Salad bar" are Restaurants.

Not seen for real: the Google price fallback and "Prices may have changed", because no trial place has a price range. Both are unit tested.

`ask_all` in `nettworth/ai.py` now runs many calls at once for both `make ratings` and `make menus`. After any failure it cancels waiting calls and saves answers already on their way. Tested with simulated failures only.

**24 December 2026: website menus and a new spend rule, both asked for by the owner.** 16 of 20 places now have a readable menu: 11 from photos and 5 from their own websites, including 4 of the 5 restaurants. This replaces the "restaurants are the gap" finding above.

- **From websites:** Fortuna, Bar-Roque Grill, Shukuu, Cenzo and Group Therapy. It took 14 AI calls. A run with nothing new to read takes a few seconds.
- **Still without a menu:** Unatoto's is only pictures inside its web page, which are not read. ICE&TIME's site gave a "not found" error. nesuto's site sells whole cakes and has no cafe menu page. Ri Ri Cha has no website on Google.
- **Website links:** Google lists them and gosom returns them, but `make listings` used to drop them. It now keeps them. For the trial they were looked up by name and written straight into the local database, so another copy of the database has none until `make listings` runs.
- **New spend rule:** restaurants use average main + average drink, everywhere else average main alone. "Average" was taken as the mean. The first run gave Fortuna and Cenzo "$100+" and The Wired Monkey "$30–40", because bottles counted as single drinks (up to $598 before charges). Drinks printed at $40 or more are now left out. Bands: Fortuna and Cenzo $60–70, Bar-Roque $40–50 est., Shukuu $30–40, Group Therapy $20–30.
- **Drinks only:** a bar or coffee stand with no food prices still uses two average drinks, because the new rule has no main to average.
- **Sizes:** every size of a dish still counts separately, so Ah Zhong stays at "$10–20".
- **Checked:** the "Nett on menu" label for Group Therapy and the missing charges note for Bar-Roque match their PDFs. In 3 PDFs (222 items), a rough text search found the AI's price near the dish name for 204. Of the 18 others, 10 were checked by eye and all were right; the PDF just stores names and prices apart. The search can miss errors, so this is not an accuracy score. Ticket 06 covers photos only.

**24 December 2026: typical spend is now per person, as the owner asked.** This settles the open question about sizes and replaces the bands above. It is worked out from stored readings, so it needed no AI calls.

- Alcohol counts only at a Bar. A dish in several sizes counts once, at its smallest. "2 pax" portions are divided by the number of people.
- The rule of at least 3 prices still counts every size, so a stall with one dish in three sizes has enough.
- Drink sizes are not reduced to the smallest, because a larger beer is still for one person.
- **Bands that changed:** Ah Zhong $10–20 to Under $10; Fortuna and Cenzo $60–70 to $50–60; Shukuu $30–40 to $20–30. The other 12 places with a menu kept theirs.
- **Known limit:** the number of people is taken from the dish name. A large dish typed Main that does not say it is for sharing still counts in full.
