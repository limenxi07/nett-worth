# Glossary

The words this project uses, in code, tests and the app. Rules are in `.scratch/mvp/spec.md`.

- **Listing**: one business as Google Maps describes it, before any rules are applied.
- **Candidate**: a listing that qualifies: open, serves food or drink, in the area, and with enough reviews.
- **Place**: a candidate picked for the app. There are at most 200.
- **Trial place**: one of the 20 places (8 hawker stalls, 12 others) used to test the pipeline in slice 0. They are spread evenly from most to least reviewed.
- **Place type**: exactly one of Hawker, Restaurant, Bar or Cafe.
- **Hawker**: the place type for a stall in any hawker centre, food court or kopitiam. Not the same as a hawker stall.
- **Hawker stall**: a place inside one of the three named centres: Amoy Street Food Centre, Maxwell Food Centre or Lau Pa Sat. Used only for choosing places, including the limit of 60 stalls. Every hawker stall has the place type Hawker, but not every Hawker place is a hawker stall. It needs 20 Google reviews to qualify, where other places need 100.
- **Cuisine**: 1 to 3 labels such as Teochew, or Unknown. From Google's categories, then the place's name, then its menu, then counted reviews if at least 3 name it.
- **Category**: any of Coffee, Matcha, Desserts and Drinks, or none. Drinks means alcohol. Not the same as Google's categories, such as "Dessert shop".
- **Shown / Internal**: whether a field may be public, or stays in SQLite.
- **Group pin**: one pin on the map for places too close together to tap separately. Tapping it shows only those places in the list.
- **Counted review**: a review that Reviews+ uses. Blank, low-detail and freebie reviews are not counted, whatever their star rating.
- **Dish mention**: one counted review naming a dish, with a positive, neutral or negative opinion of it. A review counts once for each dish. How many there are is internal. A positive or negative one is a **clear opinion**; only those decide the dish lists.
- **Reviews+**: the app's stricter rating. It is the mean star rating of a place's newest 50 counted reviews.
- **Nett**: the price actually paid, with any service charge and GST included.
- **Reading**: what the AI copied from one photo or website page: dishes, printed prices, any note about charges, and a short description in its own words where the menu has one. Rules turn a place's readings into its menu.
- **Main menu photo**: the newest photo with at least 3 priced items. Its date is the one shown with the menu.
- **Website menu**: a menu read from the place's own website. A Restaurant uses it before photos. A Cafe or Bar uses it when it lists at least twice as many dishes as its photos. Any place uses it when its photos give no menu.
- **Promotion**: a dish from an offer or special menu, on the website or in a recent photo, that a website menu does not list. Shown apart from the menu, and not counted in typical spend.
- **Typical spend**: the nett cost of a typical meal for one person, shown as one $10 band, e.g. "$10–20". For a Restaurant it is the average (mean) main plus the average drink. For any other place type it is the average main alone. Alcohol counts only at a Bar.
- **Aircon evidence**: one review or photo that says or shows whether a place has aircon. One is enough for an answer, but not to contradict what is usual for its hawker centre or mall.
- **Partial**: the aircon answer for a place with both an air-conditioned room and other seating, such as tables outdoors.
- **Date night**: the tag for a place where at least 2 of the newest 60 reviews suggest a date, with words such as "romantic" or "anniversary". Hawker places are not assessed.
- **Refresh**: one run of `make refresh`, which updates every place. A run that stops is carried on by the next one, for up to 7 days.
- **Top-up**: fetching the newest 100 reviews of a place with fewer than 50 counted ones, with Apify credit left over.
- **Price check**: a small AI model saying whether a photo shows any price, so that the larger one reads only those.
- **Override**: a correction in `overrides.yaml`, with its date, made by the owner on the review screen or typed by hand. It wins over what was found, at every refresh.
- **Review item**: something the app could not settle, which `make review` asks the owner about. It is listed again if the data behind its answer changes.
- **Hidden place**: a picked place kept out of the app because an override hides it, or because it is over 150 m from its postal code, that code is missing or unknown to OneMap, or its Google Maps link would not work.
- **Interchange**: a station where two or more lines meet.
- **Transfer**: walking from one line's platform to another's at an interchange. The wait for the next train is counted separately. The two directions can take different times.
- **Travel time table**: the minutes by train between every two MRT or LRT stations, worked out by the MRT router and looked up by the app. It includes one wait for each train, and a walk to or from another station nearby where that is faster, but no walking to or from a station's own entrance.
- **Starting point**: where the user is travelling from. The default is Raffles Place MRT.
- **Tuning examples**: the 80% of an evaluation's test set that may be looked at while improving a prompt.
- **Kept aside**: the other 20%, used only for the final score. Nobody improves a prompt to suit them. For dish opinions, each dataset's official test sentences are kept aside. Tuning examples are 400 of SemEval-2014's training sentences, and DimABSA's practice sentences.
