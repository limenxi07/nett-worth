# 23. Add the MCP connector

Status: ready-for-agent
Blocked by: 18, 22
Slice: 4
Spec: `.scratch/mvp/spec.md`, story 12, 6.14, 8.2
Needs from owner: None

## What to build

Add a public, read-only connector that uses the shared module from ticket 18.

## Acceptance criteria

- [ ] `find_places` supports every filter and sort in story 10 plus a starting point; `get_place` returns every "Shown" field of one place
- [ ] Reads only the published data files. The build fails if either tool returns an Internal field. Tested
- [ ] 20 filter combinations return the same places in the same order as the app
- [ ] Limited to 60 requests a minute per client
- [ ] A bad request returns a clear error
- [ ] An AI assistant using only the connector correctly answers "aircon place under $20 nett near Telok Ayer that is open on Saturday"

## Comments

**24 December 2026: notes from ticket 17.** `connect` in `app/server/start.ts` finds addresses and the ways to stations, and `travel.ts` does the rest. The connector can call both. Cloudflare functions go in `app/functions`. Keep only finished values between requests there, never a promise, because one request cannot wait for another's. `/api/start` has no request limit: consider giving it the same one as the connector.

**24 December 2026: notes from ticket 18.** `findPlaces` in `app/src/find.ts` has every filter, sort and search, and uses nothing from the browser. Give it the places in the order of `places.json`, because that settles exact ties, and a journey for each from `travel.ts`. `spendUnder: 20` finds the bands up to "$10–20"; check that it is a multiple of 10. It has "open now" for a given time, but not "open on Saturday", which the assistant must read from the hours or needs a filter of its own.

**28 December 2026: notes from ticket 19.** For "aircon place", ask `findPlaces` for `aircon: ["Yes"]`, which finds Partial places too. Partial means an air-conditioned room and other seats, such as tables outside. When giving an answer, say if `aircon.source` is set: it is then only what is usual for the hawker centre or mall.

**28 December 2026: notes from ticket 20.** `cdcVouchers` in `Query` finds "On official list" and "Reviews say yes". Give each place's answer in words, so an assistant never reads "Not found on official list" as "Not accepted".

**28 December 2026: notes from ticket 21.** `get_place` returns `peak_times` as ticket 22 describes it. It has no filter. The tool's description must not call it live, or an assistant may answer "is it crowded now?" with it.

**29 December 2026: notes from ticket 26.** `dateNight: true` in `Query` finds only places with the tag. Untagged places are left out and never counted in `unknown`. The tools must not say that a place without the tag is unsuitable or was not assessed, so `get_place` should say nothing about date night when `date_night` is `null`, or its description must explain it as ticket 22 does.

**29 December 2026: notes from ticket 22.** `app/public/data/schema.json` describes every field, with its units and what null means, and `app/public/llms.txt` says how to read them. Use their words in the tools' descriptions, so the two never disagree. Three things an assistant could get wrong: `hours` are for the week they were collected in, so they can be holiday hours (the trial places' are for Christmas week, which matters for "open on Saturday"); a band from "From menu, no drink prices" or "From Google, charges unknown" must be given with its source; and prices with `estimated` need "est.". `mistakes` in `nettworth/public_schema.py` checks data against the schema. An address that does not exist on the site gives the app's page with status 200, so check that a data file is JSON before using it. Link to the connector from `llms.txt` once it is live.

**29 December 2026: notes from ticket 29.** Share its request limit, in `app/server/limit.ts`: `const allows = limiter(60, 60_000)`, made once and kept between requests, then `allows(clientOf(request))` for each request. It counts any 60 seconds, not clock minutes. It is kept in memory, so each Cloudflare location counts apart: say so where the limit is described. `/api/start` still has none. In `make app`, add the connector's path to the list in `app/vite.config.ts`, which passes on only the body and the `Origin` header. The connector must not send reports.
