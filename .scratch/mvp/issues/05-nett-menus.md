# 05. Read menus and calculate nett prices and typical spend

Status: ready-for-agent
Blocked by: 02
Slice: 0
Spec: `.scratch/mvp/spec.md`, stories 4 and 5, 6.5, 6.6, 6.12 (place type)
Needs from owner: None

## What to build

Choose the best menu photos, read dishes and prices, apply the charge rules and calculate typical spend for the trial places. Place type is worked out here because the charge rules depend on it.

## Acceptance criteria

- [ ] Uses the newest photo with at least 3 priced items, plus other photos posted within 90 days of it; undated photos only when no dated one qualifies
- [ ] If a dish appears twice, the newest price is used
- [ ] Each dish is stored as Main, Side, Drink, Dessert or Other, and marked if it is a coffee, matcha, dessert or alcoholic drink (ticket 10 needs this for categories)
- [ ] Place type is exactly one of Hawker, Bar, Cafe or Restaurant, using the first rule in section 6.12 that fits. Unit tested
- [ ] Every row of the charges table in section 6.5 is unit tested; a $10.00 "++" dish gives $11.99
- [ ] Each dish has one nett price. The printed price is stored as internal
- [ ] A place that is not Hawker, with nothing readable about charges, stores both × 1.00 and × 1.199, and uses × 1.199 marked "est.": a $10.00 dish gives "$11.99 est.". A Hawker place with no charges mentioned is "Assumed nett"
- [ ] Typical spend is the median main plus the median drink, from nett prices, and needs at least 3 priced mains
- [ ] The fallbacks in section 6.6 apply in order: median of at least 3 food items plus median drink; two median drinks (at least 3 drinks, no food prices); food alone, labelled "From menu, no drink prices"; the middle of Google's range, labelled "From Google, charges unknown"; otherwise Unknown. Each is unit tested
- [ ] The result is one $10 band, from "Under $10" to "$100+", and the exact figure is stored as internal. A boundary goes in the higher band, so $20.00 is "$20–30". Unit tested at the boundaries
- [ ] The band is marked "est." if any price used is an estimate
- [ ] "Prices may have changed" is set when the menu figure before charges is more than $5 outside Google's range, where a Google range is available
- [ ] Prints menus for the trial places and how many of the 20 are readable

## Comments

**23 December 2026: notes from ticket 03.**

- **`ask` in `nettworth/ai.py` takes text only.** Photos need adding there: base64 through `--input-format stream-json`, as noted in ticket 03.
- `load_reviews` in `nettworth/raw.py` gives each review with its photos and dates. Images are in `data/raw/photos/<photo_id>.jpg`.
- **The Google price fallback has no data yet.** None of the 20 trial places has a price range (ticket 01), so the "From Google" step needs Apify or will give Unknown.
- About 51 reviews in 15 of the 20 places mention a dollar price, by a rough keyword search. The spec does not use these.
- 8 AI calls at once worked without errors. Follow `_label` in `nettworth/rate.py`: save after each group, so a stop loses little.
