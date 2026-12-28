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
