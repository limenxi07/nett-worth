# 22. Publish the data for AI agents

Status: ready-for-agent
Blocked by: 14, 19, 20, 21, 26
Slice: 4
Spec: `.scratch/mvp/spec.md`, story 12, 6.4, 6.14
Needs from owner: None

## What to build

Publish the derived data with a schema and a plain-language guide.

## Acceptance criteria

- [ ] `/data/places.json` holds every place and every field marked "Shown" in section 6.14, readable without an account
- [x] `/data/schema.json` describes each field and its units, and the published data validates against it on every build
- [x] `/llms.txt` explains the data and links to both files
- [x] The build fails if any Internal field is public: how many reviews suggest a date night, exclusion tallies, dish mention counts, printed price, price without charges, or exact spend figure. Tested for each
- [x] No review text, reviewer names or photos are included
- [ ] If date night is held back (ticket 26), its field is left out of the data and schema

## Comments

**28 December 2026: notes from ticket 20.** `cdc_vouchers.answer` comes from GovTech's CDC Vouchers GoWhere list, used with permission given to the owner, not under an open licence. Say so in the data description, so that nobody thinks they may copy it onwards. `cdc_vouchers.date` is the day the list was fetched, or the date of the latest review if the answer is from reviews. "Not found on official list" does not mean "Not accepted".

**28 December 2026: notes from ticket 21.** `peak_times.busiest` is a list of up to 2 finished lines, busiest first, such as "Fri, lunch (12–2 pm)". `peak_times.queue_mealtimes` is a list of mealtimes at which at least 3 reviews mention queues, used only if there are no popular times. If both are empty, the answer is Unknown. `peak_times` is null, which also means Unknown, if there are no popular times and reviews that were never collected or read could still give an answer. The guide must say that these are usual times, never live.

**29 December 2026: built and tested, but not online yet. It waits for ticket 26.**

- **Files:** `app/public/data/schema.json` (JSON Schema, 2020-12), `app/public/llms.txt`, and `nettworth/public_schema.py`, which `npm run build` runs after `public_fields.py`. It uses the `jsonschema` package.
- **One list of fields:** the schema is written by hand, and a test fails unless its fields are exactly the Shown ones in `public_fields.py`. Other tests check that each field has a description, that each field that can be null says what null means, and that its allowed values are the ones in the code. Every test that publishes invented places also checks them against the schema.
- **Internal fields:** each of the 8 is tested in `places.json`, the schema, the guide and the app's code. A real `npm run build` was also tried with each name in `places.json`, and failed each time.
- **Hours are not "usual" hours.** The first draft said so, and the review caught it. The trial places' hours are for Christmas week (ticket 13), so the schema and guide warn about it.
- **The review compared every sentence with the code**, and corrected about 15. The surprising ones: a dish list is null only if no dish was found as well, a band "From menu, no drink prices" has no drink, and `aircon.source` can be null because its source is not certain.
- **Decision:** no licence is stated, because the owner has not chosen one. The guide says that none has been set, and that the CDC answers must not be copied onwards.
- **Unknown paths:** Cloudflare and the test server answer an address that does not exist with the app's page and status 200. A real file is served as itself, which a browser test checks. So a mistyped data address gives HTML, not an error. Not changed, because the ticket does not ask for it. A `404.html` in `app/public` would.
- **Still to do:** add `date_night` to the schema and guide once ticket 26 is on `main`, take it out of `not_yet` in `tests/test_public_schema.py`, then deploy and check the three addresses on the live site.
