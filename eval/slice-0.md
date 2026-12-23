# Slice 0: results of the 20-place trial

24 December 2026. AI scores come from [report.md](report.md). The owner's decision is in ticket 09.

## Checks

| Check | Pass mark | Result | Verdict |
|---|---|---|---|
| Counted reviews collected | 20 or more for at least 15 of 20 places | 20 of 20 places. The lowest is Lin Da Ma, with 21 | Pass |
| AI evaluation, except date night | Every pass mark in spec section 8.1 | All 7 passed, 5 of them under rules changed along the way (see below) | Pass |
| Date night evaluation | 80% of places right | 95%: 19 of 20. Does not block slice 1 | Pass |
| Places with a readable menu | At least 10 of 20 | 17 of 20. nesuto, ICE&TIME and Ri Ri Cha have none | Pass |
| Popular times | Record only | 0 of 20 places, and 0 of all 662 listings | Rely on review mentions |
| Apify cost for 200 places | US$5 a month | About US$0.55 | Pass |
| AI cost for 200 places | US$10 a month for paid AI | No charge on the Pro plan. US$25 to US$57 at paid prices | **Pass on the plan, fail if paid** |

### Rules that changed after scores were seen

These passes are weaker evidence than an untouched test would be.

| Test | First result | What changed | Result now |
|---|---|---|---|
| Real menu photos | 46.9%, fail | Sonnet replaced Haiku (84.7%, still a fail), then the check stopped counting differences in wording | 91.3%, pass |
| Restaurants' websites | 79.6%, fail | The same two changes | 99.1%, pass |
| Dish opinions | 72.3% and 72.5% if a missed dish is wrong, fail | Only dishes the AI found are judged. Changed after tuning scores, before the final ones | 93.7% and 93.2%, pass |
| Aircon | 6 of 6 right, 14 Unknown, pass | One piece of evidence is enough, instead of two | 12 of 13 right, 7 Unknown, pass |
| Date night | 4 of 5 right, 15 not assessed, pass | Reviews decide, instead of photos | 19 of 20 right, pass |

The real menu tests measure how often two AI models agree, not how often they are right.

## Projected cost for 200 places

### Apify

The 1,200 trial reviews cost US$0.055, so 12,000 cost about US$0.55. Everything this month, including tests and the 40 evaluation places, came to US$0.29.

### AI at paid prices

Measured on 24 December 2026 from 62 real calls on trial data, using the tokens Claude Code reported and Anthropic's published prices: Haiku 5.5 at US$0.10 in and US$0.50 out per million tokens, Sonnet 5.6 at US$2 and US$10.

| Step | Model | Calls for 200 places | Cost |
|---|---|---|---|
| Menu photos | Sonnet | 2,960 | US$38.40 |
| Restaurants' website pages | Sonnet | 300 to 700 | US$6.20 to US$14.40 |
| Aircon in photos | Haiku | 2,960 | US$1.40 |
| Joining dish names | Sonnet | 200 | US$1.10 |
| Reading dishes | Haiku | 200 | US$0.80 |
| Review topics | Haiku | 480 | US$0.80 |
| Review labels | Haiku | 480 | US$0.50 |
| **Total** | | | **US$49 to US$57** |

Anthropic's batch service halves this, to US$25 to US$29. Reading menus is about 90% of the cost.

**How sure this is:** the total could easily be off by a third. Only 16 menu photos and 8 pages were measured, and one long menu cost six times the average empty photo. Pages are the least certain: Izakaya Unatoto has 28 of the trial's 44. This is for the first load. Later refreshes read only what is new.

### AI on the Pro plan

There is no charge, and extra usage is turned off, so reaching a limit stops the run instead of costing money. The share of the plan is known only roughly. 117 measured calls and 144 more for the test below, worth about US$1.07 at Claude Code's own rates, were made while the 5-hour figure rose from 61% to 64% and the weekly one from 30% to 31%. Those rises also include the owner's Claude session, and are rounded to 1%.

By the same rates, 200 places are worth US$62 to US$73. So the first load needs **at most about three 5-hour allowances**, and probably less. Its share of the weekly limit could not be measured: a rise of 1% is too small to scale up. The commands save each answer and carry on after a stop, so the work can be spread over several days.

### Fallback: read fewer photos with Sonnet

The spec's fallback is to fetch fewer photos. A better version was tested on the trial's photos: Haiku first says whether a photo shows any price, and Sonnet reads only those that do.

- Only 54 of the 295 trial photos show a price.
- Haiku kept **all 54**, with all 1,203 of their prices.
- It also sent on 21 of the 90 other photos tried. So Sonnet would read about 37% of photos.

| | Now | With the Haiku check |
|---|---|---|
| Paid, standard | US$49 to US$57 | US$31 to US$39 |
| Paid, batch | US$25 to US$29 | US$15 to US$19 |

This helps, but **paid AI still goes over US$10 for the first load**. It would need two months, a higher limit, or fewer places. The check was tried once, and "shows a price" was judged by Sonnet's own readings, so a menu that Sonnet missed would not show up here.

## Unverified items in spec section 9

| Item | Result |
|---|---|
| Apify returns newest-first reviews with photos and dates for US$0.35 per 1,000 or less | **Confirmed.** About US$0.05 per 1,000 |
| gosom works on the owner's Mac | **Confirmed** |
| gosom returns popular times without signing in | **False.** None of 662 listings has them |
| Enough places have recent, readable menu photos | **False for restaurants, confirmed for stalls.** Photos alone gave 11 of 20 places a menu when read with Haiku: all 8 stalls, but none of the 5 restaurants. Websites bring it to 17. Every photo with a price is from the last 12 months |
| AI cost stays within US$10 for the first load | **False at paid prices.** No charge on the Pro plan |
| The GoWhere list can be fetched and reused | **Still open.** Ticket 20, which the owner wants to handle separately |
| OneMap returns usable ride times | **Still open.** Ticket 16, which needs a OneMap account |
| SemEval-2014 can be downloaded and used | **Confirmed.** Academic, non-commercial use only, and no sharing. DimABSA forbids commercial use too |

## Before raw data is deleted

- **Every label in spec section 6.4 is stored** for all 20 places: 1,200 of 1,200 reviews have an exclusion label and topics (aircon, CDC vouchers, queues, cuisines, categories), and 295 of 295 photos have a menu and an aircon reading. All 20 places have dishes, a menu result and an aircon answer. Date night is stored for the 12 that are assessed; Hawker places are not.
- `make eval` can still write its report from saved answers.
- **What is lost:** a newer model, or a changed prompt, could not be tested on the same real menus, aircon places or trial reviews. Collecting reviews again costs about US$0.06 for each set of 20 places, but would bring different ones.
