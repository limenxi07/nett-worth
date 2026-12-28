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
- [ ] `/data/schema.json` describes each field and its units, and the published data validates against it on every build
- [ ] `/llms.txt` explains the data and links to both files
- [ ] The build fails if any Internal field is public: how many reviews suggest a date night, exclusion tallies, dish mention counts, printed price, price without charges, or exact spend figure. Tested for each
- [ ] No review text, reviewer names or photos are included
- [ ] If date night is held back (ticket 26), its field is left out of the data and schema

## Comments

**28 December 2026: notes from ticket 20.** `cdc_vouchers.answer` comes from GovTech's CDC Vouchers GoWhere list, used with permission given to the owner, not under an open licence. Say so in the data description, so that nobody thinks they may copy it onwards. `cdc_vouchers.date` is the day the list was fetched, or the date of the latest review if the answer is from reviews. "Not found on official list" does not mean "Not accepted".

**28 December 2026: notes from ticket 21.** `peak_times.busiest` is a list of up to 2 finished lines, busiest first, such as "Fri, lunch (12–2 pm)". `peak_times.queue_mealtimes` is a list of mealtimes at which at least 3 reviews mention queues, used only if there are no popular times. If both are empty, the answer is Unknown. `peak_times` is null, which also means Unknown, if there are no popular times and reviews that were never collected or read could still give an answer. The guide must say that these are usual times, never live.

**29 December 2026: notes from ticket 26.** `date_night` is `true` for a place with the tag, and `null` for every other place. It is never `false`, and it is always there. In the schema, allow only `true` and `null`. `null` means "no tag", and the data does not say why: the place may not be assessed (Hawker places never are), or too few reviews may suggest a date. So unlike most fields, `null` must not be described as "Unknown", "not assessed" or "unsuitable". Describe `true` as "at least 2 of its newest 60 reviews suggest a date night, or the owner said so", and give the app's note, "Based on what reviews say". Date night is not held back, so the last acceptance criterion does not apply: the field belongs in the data and the schema. The Internal count is `date_night_reviews`.
