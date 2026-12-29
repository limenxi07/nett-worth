# Nett Worth: spec

*See what a meal in the CBD really costs.*

Status: approved, 22 December 2026. Revised 23 December 2026: place details, date night, single nett price, spend bands (section 6.14 lists every field). Revised 24 December 2026: aircon rules (section 6.7), date night from reviews instead of photos (section 6.13), latest AI models (section 6.2).

## 1. Problem, and who has it

People in Singapore choosing where to eat have to combine Google Maps, food blogs, the CDC voucher site and a transport app. Even then:

- Google ratings are inflated by blank and incentivised reviews.
- Menu prices often leave out service charge and GST, so the bill is up to 19.9% higher than expected.
- Aircon, CDC voucher acceptance and peak times are hard to filter for.
- AI assistants tend to answer from blogs because they have no structured Singapore food data to read.

**Primary user:** the owner, choosing where to eat in the CBD.
**Secondary audience:** recruiters and interviewers viewing it as an undergraduate computer science portfolio project, and AI agents reading its data. Emphasis: software engineering, with automated AI evaluation as the standout.

Existing products cover parts of this (Burpple, Breadcrumb SG, CDC Voucher Finder SG, Google Maps). None found combines nett prices, stricter ratings, aircon, CDC status and MRT travel time.

## 2. Solution, from the user's point of view

A phone-first web app. You set a starting point and see CBD food places on a map and in a list, sorted by travel time, rating or price. Each place shows:

- a stricter rating
- what to order and what to avoid
- the nett menu and typical spend
- cuisine, type of place and whether it suits a date night
- aircon, CDC voucher and peak-time information
- opening hours
- when each piece of information was last updated

Data is collected automatically. Anything the system cannot establish is shown as "Unknown", never guessed. The two exceptions are a nett price where the menu does not mention charges, and a travel time that OneMap did not give. Both are shown as estimates and labelled as such.

## 3. User stories and acceptance criteria

### 1. See travel time from my starting point
- Opens with results already showing, using Raffles Place MRT as the default starting point.
- Accepts an address, a postal code, an MRT/LRT station, or the device's location.
- Shows total minutes for every place, with the route used, e.g. "Bedok → Tanjong Pagar, then 4 min walk".
- Shows each place's nearest MRT station and walking minutes from it.
- Total time follows the method in section 6.3.
- If the place is within 1.5 km in a straight line and walking is faster, shows the direct walk instead.
- If OneMap fails, shows a distance-based time labelled "rough estimate".
- Has a link that opens public transport directions in Google Maps.

### 2. See a stricter rating (Reviews+)
- The rating is called "Reviews+" everywhere in the app.
- The rating is the mean star rating of the newest 50 **counted** reviews, using the rules in section 6.10.
- Blank, low-detail and freebie reviews are excluded, at every star level.
- Shown to one decimal place, with the number of reviews used and their date range. No margin of error is shown.
- With 20 to 49 counted reviews, uses all of them and shows the count.
- With fewer than 20, shows "Not enough data" and no number.
- If even one collected review from the last 12 months says the place gives something in exchange for a review, shows the label "Freebies for reviews", with no count. No points are deducted.
- Exclusion tallies are not shown in the app or included in the public data. They appear only in the refresh summary, for checking.
- A short "How Reviews+ works" note explains which kinds of reviews are left out, and that a dish needs at least 3 reviewers to be listed.

### 3. Know what to order and what to avoid
- Uses only the reviews counted in story 2.
- A dish appears only if at least 3 different reviewers have a clear opinion of it. Neutral mentions, such as "I had the laksa", do not count for or against a dish.
- "Order this": at least 70% of clear opinions are positive.
- "Maybe skip": at least 50% of clear opinions are negative.
- Names that mean the same dish, such as "Lei Cha" and "Thunder Tea Rice", are joined by AI and listed once. The names first read are kept, so a wrong join can be undone.
- Lists up to 5 dishes each, most-mentioned first. Mention counts are stored internally and never shown in the app, public data or MCP connector.
- If no dish qualifies, shows nothing about dishes.

### 4. See the nett menu
- Lists dish names with **one nett price each**. The printed menu price is stored but not shown.
- If the menu describes a dish, shows a short description in the AI's own words, 12 words at most. Otherwise shows nothing.
- A dish that photos or pages word differently is listed once, if its price is the same.
- Shows "Menu photo posted: [month year]", or "Photo date unknown". Never implies this is the date the menu was printed.
- Shows a warning if the photo is more than 12 months old.
- Applies charges by the rules in section 6.5 and shows which rule was used.
- If charges are unclear, shows only the higher price with "est.", e.g. "$11.99 est.". Both prices are stored.
- If the menu came from the place's website, shows "From the place's website" with a link and the date it was read, instead of a photo date.
- If the menu came from the website, promotions from the website or recent photos are listed separately, each with its month, under "Promotions".
- If neither photos nor the website give a readable menu, says "No menu found" and links to Google Maps.

### 5. See typical spend
- Shows one nett price band of $10, e.g. "$10–20", for a typical meal, calculated as in section 6.6. Restaurants include a drink; other place types do not.
- Labels the source: "From menu", "From menu, no drink prices" or "From Google, charges unknown".
- If the menu figure before charges is more than $5 outside Google's range, and that range is already available, shows "Prices may have changed".
- If neither exists, shows "Unknown".

### 6. Know if there is aircon
- Shows Yes, No, Partial or Unknown, using both review text and photos, by the rules in section 6.7.
- Shows the evidence count, e.g. "3 reviews, 2 photos". If the answer is only what is usual for the building, it says "Usual for its hawker centre" or "Usual for its mall" instead, and that any reviews and photos do not settle it.

### 7. Know when it is crowded
- Where popular-times data exists, shows the two busiest days with their peak hours and mealtimes, e.g. "Fri, lunch (12–2 pm)".
- Otherwise, if at least 3 reviews mention queues or crowds at the same mealtime, shows e.g. "Reviews mention queues at lunch". Mealtimes are Breakfast, Lunch, Tea, Dinner and Supper.
- Otherwise shows "Unknown".
- Never described as live.

### 8. Know if CDC vouchers are accepted
- Shows one of these, checked in order:
  1. "On official list", with the date checked.
  2. "Reviews say yes" or "Reviews say no", with the count and most recent date, if reviews from the last 12 months mention it and agree.
  3. "Not found on official list", including when reviews disagree.
- Never says "Not accepted" on the basis of a missing match alone.
- The CDC filter includes "On official list" and "Reviews say yes", each keeping its own label. "Not found on official list" counts as unknown.

### 9. See the basics
- Shows name, place type (Hawker, Restaurant, Bar or Cafe), cuisine (one or more, any in the world), any categories (Coffee, Matcha, Desserts, Drinks), address with unit number where known, and a Google Maps link.
- Shows opening hours for each day, "Open now" or "Closed" in Singapore time, and when the hours were last updated.
- If hours are missing, shows "Unknown" and never "Open now".
- Every group of details in section 6.14 shows when it was last updated.

### 10. Filter and sort
- Filters: cuisine, place type, date night, highest spend band, maximum travel time, minimum rating, aircon, CDC vouchers, open now.
- The cuisine filter lists Coffee, Matcha, Desserts and Drinks (alcohol) first, then every cuisine that at least one place has, most common first.
- Cuisine, place type and aircon (Yes or No) allow several choices at once; a place matching any of them is shown.
- The aircon filter's Yes also finds Partial places, because they have an air-conditioned room.
- Filters combine, and the result count updates without reloading the page.
- Sorts by travel time, rating or price. Price sorts by spend band, because the exact figure is internal; equal bands are ordered by travel time. Places with missing values come last. Equal ratings are ordered by number of counted reviews, highest first.
- A place with an unknown value is hidden when that filter is on. The app says how many were hidden for that reason.
- Search finds places by name or dish.

### 11. Use it on a phone
- At 375 px wide, every feature works without sideways scrolling.
- The map and list show the same filtered places. Tapping a pin opens that place. Tapping a pin that stands for several places filters the list to those places, until the user shows them all again.

### 12. Let AI agents read the data
- `/data/places.json` holds every place and every field marked "Shown" in section 6.14, and is readable without an account.
- `/data/schema.json` describes each field and its units. The published data validates against it.
- `/llms.txt` explains what the data is and links to both files.
- A public, read-only MCP connector offers two tools: `find_places` (every filter and sort in story 10, plus a starting point) and `get_place` (all details of one place).
- For the same filters and starting point, `find_places` returns the same places in the same order as the app.
- Requests are limited to 60 a minute per client, and a bad request returns a clear error.

### 13. Refresh the data with one command
- `make refresh` collects, analyses, validates and builds the data, then prints a summary: places added, changed, closed and failed.
- Before spending anything, it prints the estimated scraper and AI cost and stops if either is over its configured limit.
- If a run fails or is interrupted, the published site keeps the previous data and the run can resume.
- It stops without publishing if validation fails or if the number of places drops by more than 20%.

### 14. Correct a mistake
- An entry in `overrides.yaml` can change any field of a place or hide the place, and survives later refreshes. It can also show a place that a refresh hid. It has the date it was made.
- Corrected charges, dishes and place types are used before nett prices and typical spend are worked out. Any other field replaces what was found.
- An unknown place or field, or a value a field cannot have, stops the command with a message. A correction that no longer has anything to change, such as a dish that left the menu, is only listed.
- Every place page has a "Report an error" link (ticket 29). It opens a short form in the app, which needs no GitHub account. A server function opens an issue with the place's name and ID in a separate private repository. The form asks for no personal details, and never says a report was sent unless GitHub accepted it.
- On their own Mac only, the owner can review what the app could not settle, with the evidence, and answer it (ticket 28). Until an item is answered, its photo is kept after a refresh, never in the repository or on the site. If the data behind an answer changes, the answer still applies, but the item is listed again. Train ride times set by hand (ticket 16) and walks between trains that are in doubt (ticket 30) are listed too, and so are places whose aircon is Unknown (ticket 19).
- On the same screen, the owner can search for any place and correct its name, address, place type, cuisines, charges, dish names and nett prices, or hide it or a dish.
- If the owner gives a link to a menu, the next refresh reads it for prices. Until then, or if it cannot be read, the app links to it.

### 15. Find a place for date night
- A "Date night" tag appears on places whose reviews pass the rule in section 6.13.
- The tag has a note: "Based on what reviews say".
- Places without the tag show nothing. The app never says a place is unsuitable.
- The tag is separate from place type, so a Restaurant, Bar or Cafe can have it. Hawker places cannot.
- How many reviews suggested it is stored internally and never shown.

## 4. First version: the smallest useful release

**Area:** within 500 m in a straight line of Raffles Place, Telok Ayer or Tanjong Pagar MRT stations, plus all stalls in Amoy Street Food Centre, Maxwell Food Centre and Lau Pa Sat.

**Which places qualify:** open food and drink businesses with at least 100 Google reviews, or at least 20 for stalls in the three hawker centres. No minimum star rating.

**Limit:** 200 places. If more qualify, take the 60 hawker stalls with the most reviews and the 140 other places with the most reviews. If either group falls short, fill from the other.

**Features:** all 15 stories, released in slices. Each slice is put online and usable before the next begins.

| Slice | What goes live | Stories |
|---|---|---|
| 0 | Data trial, nothing public | - |
| 1 | Map and list, nett menus, typical spend, Reviews+, dishes, basic details, refresh command, corrections | 2, 3, 4, 5, 9, 11, 13, 14 |
| 2 | Travel time with the MRT router, all filters and sorts | 1, 10 |
| 3 | Aircon, CDC vouchers, peak times, date night | 6, 7, 8, 15 |
| 4 | Web design (ticket 27), public data files, MCP connector, finished README and evaluation report | 12 |

Filters that depend on aircon, CDC or date-night data appear in slice 3. Until a slice ships, its fields are left out of the app rather than shown as "Unknown".

### Slice 0: a 20-place trial

Run the pipeline on 20 places (8 hawker stalls, 12 others) and run the automatic evaluation in section 8.1. No hand-labelling is needed.

| Check | Pass mark | If it fails |
|---|---|---|
| Counted reviews collected | 20 or more for at least 15 of 20 places | Try another Apify scraper, then reconsider the rating rule |
| AI evaluation | All pass marks in section 8.1, except date night | Improve the prompt, then try a stronger model |
| Date night evaluation | Its pass mark in section 8.1 | Does not block slice 1. Hold the tag back until it passes |
| Places with a readable menu | At least 10 of 20 | Continue, but make Google's price range the main source |
| Popular times present | Record only | Rely on review mentions |
| Cost | Projected 200-place cost within the limits in section 6.2 | Fetch fewer reviews or photos |

Do not start slice 1 until the review, AI evaluation and cost checks pass.

## 5. Expansion

Areas are defined in `areas.yaml`, so adding one needs configuration, not new code.

**Wider city centre is the only planned expansion.** Adds Chinatown, City Hall, Bugis, Marina Bay and Clarke Quay, for about 500 places in total, plus favourites saved on the device.

- **Starts when:** all slices have been live for 4 weeks, two refreshes have completed, and the success measures in section 10 are met.
- **Review collection cost:** about 300 new places × 60 reviews = 18,000 reviews, or about US$6.30 at US$0.35 per 1,000. That is 2 months of Apify free credit. The first version needs about US$4.20, or 1 month.

**Not goals.** Neighbourhood food hubs and island-wide coverage are possible future directions only. They may get one line in the README, and nothing should be built in preparation for them. Reason: 200 reliable places make a better project than 5,000 unreliable ones.

## 6. Technical decisions, with reasons

### 6.1 Structure
- **Collection and analysis:** Python, run on the owner's Mac, with SQLite for working data. Reason: no server cost, and strong data tooling.
- **Web app:** React and TypeScript built with Vite, published as static files. Reason: 200 places need no database.
- **Map:** MapLibre with OneMap tiles and the required attribution. Reason: free and Singapore-specific.
- **Hosting:** Cloudflare Pages free tier, with one small server function that calls OneMap. Reason: the OneMap credentials must stay out of the browser.
- **MCP connector:** a second small server function on the same hosting, reading the published data files. The app and connector share one filtering, sorting and travel-time module, so they cannot disagree.
- **Secrets:** kept in `.env` and hosting settings, never committed.

### 6.2 Data sources and limits

| Data | Source |
|---|---|
| Listings, hours, listing photos, menu links, popular times, price level | gosom/google-maps-scraper (open source, run in Docker, or by its Mac instructions if Docker fails) |
| Newest reviews and their photos | An Apify Google Maps reviews scraper on the free plan, sorted newest first |
| Restaurants' menus, cafes' and bars' menus where the website lists at least twice as many dishes as photos, and any place's menu where no photo shows one | The place's own website, from the link on its Google listing |
| Google price range, e.g. "$10–20" | Apify, only where the menu gives no range |
| CDC voucher merchants | CDC Vouchers GoWhere public list, with GovTech's permission |
| Addresses, walking and feeder-bus routes, ride times between neighbouring stations | OneMap API |
| Station locations | OneMap API. It has them with line codes, so LTA DataMall and its key are not needed |
| Reading reviews and photos | **Trial:** Claude Code (`claude -p`) on the owner's Pro plan, using a small model with image support, set in configuration by name, so it is always the latest version. **After the trial:** the same, for all 200 places. The owner chose this on 24 December 2026. A small model first picks the photos that show a price, and only those are read for menus |

- First load: newest 60 reviews and up to 15 photos per place, newest first.
- Later refreshes: reviews newer than the last run. Any leftover Apify credit is used to fetch the newest 100 reviews for places with fewer than 50 counted reviews.
- Default monthly limits: US$5 for Apify and US$10 for paid AI. While AI runs on the Pro plan it is not charged, so `limits.yaml` limits the number of AI calls in one refresh instead. Trial AI use has no charge, but shares the Pro plan's usage limits with the owner's other Claude use.
- All AI calls go through one module, so the provider can be changed. The published app never uses the owner's plan.
- AI calls that read reviews or photos get no tools, so instructions hidden in a review cannot make them act.
- No scraping while signed in to a Google account.
- If a site blocks the scraper, the run stops and reports it. It does not try to evade the block.

### 6.3 Travel time
Total = starting point to station A + station A to station B + station B to the place.

- **A** is each of the 2 stations nearest the starting point; **B** is each of the 2 stations nearest the place. Use the fastest of the 4 combinations.
- **Start to A:** fetched live from OneMap. Uses the faster of walking and public transport, so feeder buses count.
- **A to B:** looked up in a table made by the project's own MRT router (section 6.11). If A and B are the same, the time is 0.
- **B to place:** walking time, precomputed with OneMap.
- **Starting at a station** needs no live request: A is that station, at 0 minutes. The table already allows for walking to another station nearby.
- **Time of day:** public transport is for leaving at 12:00 next Wednesday, like the table, and includes the wait for the first bus.
- **Direct walk:** estimated from the distance, as below, and labelled "time estimated". If the start is one of the place's 2 nearest stations, OneMap's own walking time is used instead.
- **Fallback:** straight-line distance × 1.3 at 80 m per minute. It replaces only the part OneMap did not give, start to both A or both B to place, and the total is labelled "rough estimate". The train part still comes from the table.

Reason: this follows the owner's idea of storing station-to-station times, so 200 places can be sorted with a handful of live requests. Checking two stations avoids poor matches where the nearest station is on the wrong line. Known limit: it can miss a faster direct bus.

### 6.4 What is stored and shown
- The app and public data contain **derived results only**. They never contain review text, reviewer names, profile links or photos.
- "Shown" fields go in the app and public data. "Internal" fields stay in SQLite (section 6.14).
- Because raw data is deleted, every label from reviews and photos (menus, dishes, aircon, queues, CDC, date night) is made in the same collection run. Slices decide only when a field is shown.
- **Slice 0:** the trial places' raw review text and photos are kept until slice 0 ends, so every ticket works on the same reviews. On 24 December 2026 the owner chose to keep them for good. Never delete them.
- **From slice 1:** raw review text and photos are deleted when a run completes successfully, and about 7 days after it started if it does not. That limit is not strict: the next `make refresh`, `test`, `app`, `build`, `places` or `review` applies it. Photos that the owner still needs for `make review` are kept until their item is answered (story 14).
- To keep the rolling 50-review rating working, SQLite keeps one record per review: hashed review ID, date, stars, whether it had text, and labels for exclusion reason, freebies, dishes, aircon, CDC vouchers and queues.
- **In the repository:** all "Shown" derived data, so anyone can clone the project and run it with real results straight away.
- **Not in the repository:** raw review text, reviewer names, scraped photos, SQLite and secrets. Reason: a public repository would republish other people's writing, names and photos, it could be taken down, and deleted files stay in Git history. The app does not need any of it.

### 6.5 Nett price rules
Rates are set in configuration: 10% service charge, 9% GST. GST applies after service charge.

| What the menu says | Multiplier | Label |
|---|---|---|
| Nett, or prices include charges | × 1.00 | "Nett on menu" |
| Subject to service charge and GST, or "++" | × 1.199 | "Charges added" |
| Subject to service charge only, whether it says GST is included or does not mention GST | × 1.10 | "Service charge added" |
| Subject to GST only | × 1.09 | "GST added" |
| States a different service charge | That rate instead of 10% | As above |
| Place type is Hawker and no charges are mentioned | × 1.00 | "Assumed nett" |
| Any other place with nothing readable about charges | Store × 1.00 and × 1.199, show × 1.199 with "est." | "Charges estimated" |

Round to the nearest cent.

Reason for showing the higher price when unclear: one number is easier to read, and the bill should never be a nasty surprise. By IRAS's rule below, a menu that mentions no charges should already include GST. The owner kept both charges as the default anyway (24 December 2026), because places more often than not charge both.

Reason for adding no GST where only service charge is mentioned: not every place charges GST, and IRAS lets a food place show prices before GST only if it says they are subject to GST ([IRAS](https://www.iras.gov.sg/taxes/goods-services-tax-(gst)/basics-of-gst/invoicing-price-display-and-record-keeping/displaying-and-quoting-prices)).

**One dish under two names:** each photo or page is read by itself, so one dish can come back worded in two ways, such as "Ala Carte" and "A La Carte". An AI is given the place's dish names and says which mean the same dish in the same size. If it finds any, it looks once more at the names left, because one look sometimes misses many. A shorter name is joined to a longer one only if the extra words say how it is cooked, its brand or its cut. If they name an ingredient or another kind of dish, both stay. A name that looks like a misreading of another, such as "Lemon Mode Tart" for "Lemon Mochi Tart", is joined to the one that makes sense. They are joined only if the price is the same. If not, both stay and `make menus` lists them for checking.

Menu selection: use the newest photo with at least 3 priced items, and add items from other photos posted within 90 days of it. If photos show different prices for a dish, use the price most of them show. If that is a tie, use the photo with the smallest share of its prices outvoted by other photos, then the one that shows more prices, then the newest. Undated photos are used only when no dated photo qualifies.

Reason for not simply using the newest photo: it may be blurred or taken from far away. The cost is that a real price rise shows only once enough new photos have it, or after 90 days.

**Photos or website:** a Restaurant uses its own website first, and photos only if the website gives no menu. A Cafe or Bar uses photos first, unless its website lists at least twice as many dishes. A Hawker place uses photos. Any place uses its website if photos give no menu. The two are never mixed in one menu.

**Reading a website:** follow links that look like the usual menu, up to 12 pages, and read web pages and PDFs. If a menu page has almost no prices in its text, read the larger pictures on it, up to 30. A link that says "menu" may lead to another site, but go no further there. The charges table applies as usual. Skip festive, catering and event menus, and social media pages. Obey robots.txt, and leave a site alone if it refuses. Reason: diners photograph food at restaurants, not menus.

**Promotions:** where a menu came from the place's website, dishes come from the website's own promotion pages and from photos of promotions, if the menu does not list them. Each shows the month its photo was posted or its page last changed, or "date unknown". Anything over 90 days old is left out, and so are undated photos. A list of more than 10 dishes is treated as a menu, not a promotion.

**If a website contradicts itself:** use the price on the page that changed most recently, by the date the website gives. If a page has at least half of its dishes on another page at least 90 days newer, it is an old version and is left out. Two prices on one page cannot be settled this way. They are kept apart from the menu and do not count towards typical spend.

### 6.6 Typical spend
- Uses the nett prices shown in the app, so estimates are included. If any price used is an estimate, the band is marked "est.".
- **Restaurant:** average main + average drink. **Any other place type:** average main alone. "Average" is the mean. Needs at least 3 mains with prices.
- **Every price is for one person.** A dish in several sizes counts once, at its smallest. A portion marked for a number of people, such as "2 pax", counts as a main at its price divided by that number, and "2-3 pax" is divided by 2. Sharing portions that do not say how many they serve, such as a whole chicken, are left out.
- **Alcohol counts only at a Bar.** Anywhere else, the average drink leaves it out.
- A drink printed at $40 or more is left out everywhere, because it is a bottle or for sharing.
- With fewer than 3 mains, use the average of all food items (at least 3) in place of the average main. This covers cafes and dessert shops.
- With no food prices but at least 3 drinks, use two average drinks. This covers bars and coffee stands.
- At a restaurant with food but no drink prices, use the food figure alone and label it "From menu, no drink prices".
- If none of these apply, use the middle of Google's price range, labelled "From Google, charges unknown".
- Bands: Under $10, $10–20, $20–30, and so on up to $90–100, then $100+. A figure exactly on a boundary goes in the higher band, so $20.00 is "$20–30".
- The exact figure is stored internally.
- The comparison with Google's range uses the menu figure before charges are added. It is made only where a range is already available; none is paid for just to compare.

### 6.7 Aircon rules
- Each review that mentions it, and each photo that shows it, counts as one piece of evidence: aircon, no aircon, or both types of seating.
- One piece of evidence is enough. If there are more, at least 80% must agree. The result is Yes, No or Partial accordingly.
- **Newest first:** if the newest 3 pieces all agree, older evidence cannot overrule them, so aircon installed recently shows up. Older mentions of outdoor seating still count beside a newer Yes.
- **Yes and Partial do not conflict,** because a photo of an air-conditioned room cannot show the tables outside. If together they reach 80%, the answer is Partial.
- Otherwise the answer is Unknown, including when photos and reviews disagree.
- **Default:** a stall in a hawker centre starts from the centre's value in `areas.yaml` (No for all three), and a place in a mall listed there starts from Yes. The default is used if there is no evidence or it conflicts. Contradicting it takes at least 2 pieces of evidence, except that one mention of outdoor seats makes a mall place Partial.

### 6.8 CDC matching
Match on the same postal code and a similar name (at least 85% similarity after removing words such as "Pte Ltd"). Where the unit number exists in both sources, it must also match.

- Brackets, unit numbers, the hawker centre's name, Chinese characters, and anything after "@" or a dash are also removed from names, because the list does not write them the same way. A name with nothing else in it is compared whole.
- Where the postal code and unit number both match, a name also matches if it is at least 70% similar, or if one name contains the other. The shorter one must have at least 5 letters or numbers. The two sources often name one stall differently, such as "Po's Muah Chee by TauNai" and "PO'S MUAH CHEE".
- A place with several unit numbers matches if any of them does. "Stall 25" matches "#01-25".
- Reviews are used even if Reviews+ does not count them.
- The list is fetched at every refresh. If that fails, the last one is used, with the date it was fetched.

### 6.9 Peak hours
A peak hour is one at 80% or more of that place's busiest hour in the week. Popular times come by the hour, so an hour that spans two mealtimes takes the one it starts in: 5 pm is Tea and 9 pm is Dinner.

| Mealtime | Hours |
|---|---|
| Breakfast | 5:00 am to 10:59 am |
| Lunch | 11:00 am to 2:59 pm |
| Tea | 3:00 pm to 5:29 pm |
| Dinner | 5:30 pm to 9:29 pm |
| Supper | 9:30 pm to 4:59 am |

- **Busiest days:** a day is as busy as its busiest hour. If two are the same, the one busier over the whole day comes first. A day with no peak hour is left out, so there may be only one.
- **After midnight:** hours before 5 am count as the end of the day Google lists them under, e.g. "Fri, supper (10 pm–1 am)".
- **Reviews:** used only if there are no popular times. Every stored review counts, even one that Reviews+ leaves out, because it can still say truly that there was a queue.

### 6.10 Reviews+: which reviews count
A review is excluded, whatever its star rating, if it is:

- **Blank:** stars with no text.
- **Low-detail:** under 5 words and mentions no specific food, price, service or place detail. "Nice!" is excluded; "Laksa too salty" counts. Reviews in other languages are translated to English before counting words.
- **Freebie:** says the reviewer or any other customer was given or offered something in exchange for reviewing. A free birthday dessert or a 1-for-1 deal unrelated to reviewing does not count as a freebie.

Reason for the same rule at every star level: removing only 5-star reviews would push every score down artificially.

Reason for not deducting points: any penalty size would be arbitrary, and one mistaken or malicious review could damage a small business. Excluding the affected reviews removes the inflation that can be seen, and the label tells the user some may remain.

### 6.11 MRT router
The router is written for this project rather than taken from a library, and is a main talking point for the portfolio.

- **Graph:** one node per station and line, so an interchange such as Outram Park has several, plus one to start from and one to end at for each station. Edges are rides between neighbouring stations, transfers between lines at the same station, and walks of up to 12 minutes from the start, or to the end, to a station nearby. There is never a walk to another station between two trains, because OneMap's street walks leave out getting between platform and exit. MRT and LRT are included. Where a line's trains go different ways, such as the Circle Line's from Dhoby Ghaut, each way counts as a line, so going between them needs a change.
- **Weights:** ride times come from OneMap once per neighbouring pair and direction, because its trains can take longer one way (a few hundred requests instead of tens of thousands). Walks between stations nearby come from OneMap too. Rides it has no usable time for are set by hand, and the owner confirms or corrects them with `make review`. Trains pause 30 seconds at each station they pass through, as in OneMap's timetable. Transfer walks are ones people have timed on foot, for each pair of lines and direction, from a public spreadsheet (`mrt_transfers.yaml`). They replaced OneMap's on 24 December 2026. Where the two differ by over 2 minutes, or nobody has timed one, the owner confirms or corrects it with `make review`. Waiting is 3 to 5.5 minutes per train boarded, by line, from the average in OneMap's answers, set in configuration. It was 3 for every line until 24 December 2026.
- **Algorithm:** Dijkstra with a priority queue, run once from each station when the data is built. Starting at an interchange tries every line there, with no transfer charged.
- **Output:** a compact station-to-station table of whole minutes. The app only looks times up and never runs the search.
- **Rebuild:** only when the station network or settings change.

Speed targets:
- Building the full table takes under 5 seconds on the owner's Mac, excluding the OneMap requests.
- The table is under 100 KB when downloaded.
- Working out and sorting times for 200 places takes under 50 ms on a mid-range phone, once the live OneMap answers have arrived.

Accuracy target: on 200 random station pairs, at least 98% are within 5 minutes of OneMap's fastest rail-only time for a weekday 12:00 departure, with our wait for the first train added to both. Pairs with Teck Lee are left out, because OneMap's trains do not stop there. OneMap's own answer is not always its fastest. So where the router is over 5 minutes faster, OneMap is also asked for each train, change and walk on the router's route (a change from up to 8 stops either side), and the faster of the two counts. The report shows the score against OneMap's own answers too. The owner agreed this on 24 December 2026, after the router got 88% against those alone, then raised the target from 90% to 98%. With walks between trains that people have timed, the router got 97%, and the owner chose to put it live (ticket 30).

### 6.12 Place type, cuisine and categories

**Place type:** exactly one, using the first rule that fits.
1. **Hawker:** a stall in a hawker centre, food court or kopitiam.
2. **Bar:** Google's main category is a bar, pub or similar.
3. **Cafe:** Google's main category is a cafe, coffee shop, tea house, bakery or dessert shop.
4. **Restaurant:** everything else.

The 60-stall limit in section 4 still counts only stalls in the three named hawker centres.

**Cuisine:** 1 to 3 labels, or Unknown. The app shows nothing if it is Unknown.
- The owner can fill in a missing cuisine with `make review` (story 14). An answer replaces what was found and is kept at every refresh.
- Any national, regional or cultural cuisine is allowed, e.g. Swiss, Peranakan, Teochew. There is no fixed list.
- Taken from Google's categories, then the place's name, then the menu, then counted reviews if at least 3 reviewers name it. For the menu, an AI is given the dish names as text and answers with none if they do not show a cuisine (ticket 13).
- A regional label also gets its parent, e.g. Teochew and Chinese, so both filters find it.
- `cuisines.yaml` holds spellings to merge (e.g. "Switzerland" to "Swiss") and parent labels. A new label not in the file is accepted and listed in the refresh summary for checking.

**Categories:** any of Coffee, Matcha, Desserts and Drinks, or none. Drinks means alcoholic drinks and is shown as "Drinks (alcohol)". A category applies if any of these is true:
- Google's main category names it.
- At least 3 different reviewers mention it in counted reviews.
- The menu has at least 5 items of that kind.

### 6.13 Date night rules
- A place gets the tag if at least 2 of its newest 60 reviews say "romantic", "date night", "anniversary" or "candlelit". "Not romantic" does not count. This needs no AI.
- Hawker places are not assessed.
- Reason: at first an AI scored photos of the room. Customers mostly photograph food, so most places had too few photos to judge, and photos gave no place a tag that its reviews did not. The owner dropped them on 24 December 2026.

### 6.14 Every field stored for a place
"Shown" means the app, public data and MCP connector. "Internal" means SQLite only. Each group also has a last-updated date, which is shown.

| Group | Field | Possible values | Visibility |
|---|---|---|---|
| Basics | Name | Text | Shown |
| Basics | Place type | Hawker, Restaurant, Bar, Cafe | Shown |
| Basics | Cuisine | 1 to 3 labels, or nothing if Unknown | Shown |
| Basics | Categories | Any of Coffee, Matcha, Desserts, Drinks; or none | Shown |
| Basics | Date night | Tag, or nothing | Shown |
| Basics | Reviews that suggest a date night | Count | Internal |
| Basics | Address | Street, unit number if known, postal code | Shown |
| Basics | Location | Coordinates and Google Maps link | Shown |
| Basics | Nearest MRT stations | 2 stations, each with walking minutes. The app shows the nearest | Shown |
| Basics | Opening hours | Times for each day, Closed that day, or Unknown | Shown |
| Reviews+ | Rating | 1.0 to 5.0, or Not enough data | Shown |
| Reviews+ | Reviews counted | 0 to 50, with date range | Shown |
| Reviews+ | Freebies for reviews | Label, or nothing | Shown |
| Reviews+ | Exclusion tallies | Number blank, low-detail and freebie | Internal |
| Reviews+ | Order this, Maybe skip | Up to 5 dish names each, nothing if none qualifies, or Unknown | Shown |
| Reviews+ | Dish mention counts | Positive, neutral and negative counts | Internal |
| Menu | Dishes | List, or No menu found | Shown |
| Menu | Description | Up to 12 words in the AI's own words, or nothing | Shown |
| Menu | Dish type | Main, Side, Drink, Dessert, Other | Shown |
| Menu | Nett price | One price per dish, marked "est." if estimated | Shown |
| Menu | Printed price, and nett price without charges | Dollars | Internal |
| Menu | Charges | Nett on menu, Charges added, Service charge added, GST added, Assumed nett, Charges estimated | Shown |
| Menu | Photo posted | Month and year, or Photo date unknown | Shown |
| Menu | Website | Link, if the menu came from the place's website | Shown |
| Menu | Promotions | Dishes, nett prices and months from website promotions and recent promotion photos, or nothing | Shown |
| Spend | Typical spend | A $10 band, or Unknown | Shown |
| Spend | Exact figure | Dollars | Internal |
| Spend | Source | From menu; From menu, no drink prices; From Google, charges unknown | Shown |
| Spend | Prices may have changed | Warning, or nothing | Shown |
| Practical | Aircon | Yes, No, Partial, Unknown, with evidence count | Shown |
| Practical | Aircon source | Usual for its hawker centre, Usual for its mall, or nothing if its own reviews and photos decided or it is Unknown | Shown |
| Practical | CDC vouchers | On official list, Reviews say yes, Reviews say no, Not found on official list; or Unknown if the list was never fetched. With date and review count | Shown |
| Practical | Peak times | Two busiest days with hours and mealtimes; mealtimes at which at least 3 reviews mention queues; or Unknown | Shown |

Worked out live and not stored: travel time and route, and Open now, Closed or Unknown.

## 7. Out of scope for the first version

- Accounts, user reviews, comments, bookings, ordering or payments
- Live crowd levels
- Native phone apps
- Bus travel from the MRT station to the place
- Halal, vegetarian and other dietary filters
- Showing Google reviews or photos inside the app
- Anything outside the first-version area
- Writing data through the MCP connector
- Neighbourhood hubs and island-wide coverage

## 8. How it will be tested

### 8.1 Automatic AI evaluation
`make eval` runs everything below and writes `eval/report.md`, with scores, a comparison against a simple non-AI baseline, and examples of failures. It needs no hand-labelling.

| AI task | Where the correct answers come from | Pass mark |
|---|---|---|
| Reading menus | 100 generated menu images made from known dishes and prices, half with blur, tilt, glare or unusual fonts | Exact price match: 95% on clean images, 85% on distorted ones |
| Reading real menus | Two different AI models read the same 30 real menu photos independently, during a collection run before the photos are deleted | 90% of prices agree, ignoring how dishes are worded |
| Dish opinions | SemEval-2014 restaurant reviews and DimABSA (Yelp reviews, 2026), two public datasets already labelled by people | On each: 80% accuracy on the dishes the AI found, and at least 10 points above a keyword baseline. The share found is reported |
| Dish opinions, trial places | Two AI models read the same reviews | None. Reported as agreement |
| Aircon | Places with near-certain answers: stalls in open-air hawker centres (No) and restaurants inside air-conditioned malls (Yes), 10 of each, judged without telling the AI where they are | 85% of answers other than Unknown are correct |
| Date night | 10 restaurants that appear in published lists of romantic restaurants in Singapore, and 10 fast-food or food-court outlets, judged from reviews without AI | 80% correct |
| Freebie and low-detail reviews | 100 test reviews written to known labels, including traps such as free birthday desserts | 90% accuracy |

Rules for honest reporting:
- Agreement between two models is reported as "agreement", never "accuracy", because both can be wrong in the same way.
- The report states that generated menus are easier than real photos, and that the AI may have seen the public dataset during training.
- The report states that date night is a matter of taste, and that its test compares clear extremes.
- Test sets are fixed before prompts are tuned. A separate 20% is kept aside and used only for the final score. Aircon and date night have only 20 test places each, so their prompts are tuned on the trial places instead, and all 20 test places are used only for the final score.
- The report includes a chart of Reviews+ against Google's rating for every place. This is descriptive and has no pass mark.

Optional, about 15 minutes: the owner looks at up to 20 cases where the two models disagree on real menus. Nothing depends on it.

### 8.2 Other tests
- **Rules:** nett price, typical spend, ratings, dish thresholds, aircon, peak hours, CDC matching and travel-time combinations, each including missing data. Example: a $10.00 "++" dish must give $11.99, and a $10.00 restaurant dish with unclear charges must show only "$11.99 est.". Spend bands are tested at their boundaries.
- **Visibility:** the build fails if any "Internal" field in section 6.14 appears in public files.
- **Router:** small hand-made networks with known shortest routes, including interchanges and unreachable stations, plus the speed and accuracy targets in section 6.11.
- **Pipeline:** invented sample data runs end to end without internet access; an interrupted run resumes; a failed validation does not publish.
- **Privacy:** the build fails if public files or the repository contain a review-text, reviewer-name or photo field.
- **Whole journeys:** 100 random start-and-place pairs compared with OneMap public transport for a weekday 12:00 departure. At least 80% must be within 10 minutes.
- **Listings:** every place's coordinates must be within 150 m of its postal code's location, and every Google Maps link must be well formed. Failures are hidden until fixed. A stall with no postal code uses its hawker centre's; any other place without one is hidden.
- **Phone:** automated browser tests cover every story at 375 px wide in Chrome and Safari engines.
- **MCP connector:** 20 filter combinations return the same results as the app. An AI assistant using only the connector correctly answers "aircon place under $20 nett near Telok Ayer that is open on Saturday".
- **Every change:** rule, router, pipeline and privacy tests run automatically on GitHub before code is merged. The AI evaluation runs on request, because it costs money.

## 9. Risks and assumptions

### Accepted by the owner
- **Google's terms.** Scraping Google Maps breaks its terms. Google could block access, request removal or take action. Showing only derived results lowers this risk but does not remove it. Showing Google-derived data on a non-Google map is part of the same risk. This is not legal advice.

### Unverified: check in slice 0
Checked on 24 December 2026. Details are in `eval/slice-0.md`.

- The chosen Apify scraper returns newest-first reviews with photos and dates at about US$0.35 per 1,000 or less. **Confirmed:** about US$0.05 per 1,000.
- The gosom scraper works on the owner's Mac and returns popular times without signing in. Popular times are reported to be often missing. **Scraper confirmed; popular times false:** none of 662 listings has them.
- Enough places have recent, readable menu photos. **Confirmed for hawker stalls, false for restaurants,** which need their websites.
- AI cost stays within US$10 for the first load. **False at paid prices:** about US$25 to US$57. No charge on the Pro plan.
- The GoWhere list can be fetched and reused under its terms. **Unclear from the terms, settled by permission:** on 28 December 2026 the owner confirmed that GovTech allows this app to use it (ticket 20).
- OneMap returns usable ride times for neighbouring stations, for a few hundred requests in one day. **Confirmed 24 December 2026:** about 860 requests, once. Five rides are set by hand in `mrt_by_hand.yaml`.
- The SemEval-2014 dataset can be downloaded and used under its terms. **Confirmed 24 December 2026:** academic, non-commercial use only, and no sharing.

### Known risks
- **Hawker stalls may be thin.** Many have few written reviews or no separate listing, so expect more "Not enough data".
- **Scrapers break.** The site keeps its last good data, and each source sits behind its own module so it can be replaced.
- **Harm to small businesses.** "Maybe skip" could hurt a stall unfairly. Minimum mention counts and the error link reduce this. Counts are not shown, so the "How Reviews+ works" note states the 3-reviewer minimum.
- **Hidden freebie reviews.** Most people do not say they were rewarded, so some inflated reviews will still count. The label warns about this.
- **Fewer than 50 counted reviews at first.** The first load fetches 60 a place, and exclusions will leave many places below 50 until later refreshes top them up.
- **Small rating differences mean little.** With 20 to 50 reviews, a gap of 0.1 or 0.2 between two places may be chance. The review count is shown so users can judge.
- **Estimated prices can be too high.** A place that charges no service charge or GST may look up to 19.9% dearer when its menu does not say so. The "est." label warns users.
- **Date night is subjective.** Reviews may mention an anniversary at an ordinary place, and a new or quiet place may have no review that says so. The note says what it is based on.
- **Old menus.** A recently posted photo can still show old prices, so the app says "photo posted", not "menu date".

## 10. How we'll know it worked

Measured 4 weeks after slice 4 launches:

- The owner used it to choose a meal at least 8 times.
- For at least 8 of 10 meals checked against the receipt, the nett dish prices were within 5%.
- At least 70% of places have a rating.
- At least 50% of places have a menu-based price.
- At least 60% of places have an aircon answer other than Unknown.
- One full monthly refresh was completed in under 30 minutes of the owner's own effort.
- At least 5 friends have used it, and at least one change was made because of their feedback.
- The README has the one-line pitch, a live link, a short demo video, an architecture diagram, the evaluation results, and a plain explanation of the data sources and scraping trade-off.
- The owner can explain the rating rules, MRT router and evaluation without notes.
