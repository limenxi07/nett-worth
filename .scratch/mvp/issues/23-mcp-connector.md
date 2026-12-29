# 23. Add the MCP connector

Status: done
Blocked by: 18, 22
Slice: 4
Spec: `.scratch/mvp/spec.md`, story 12, 6.14, 8.2
Needs from owner: None

## What to build

Add a public, read-only connector that uses the shared module from ticket 18.

## Acceptance criteria

- [x] `find_places` supports every filter and sort in story 10 plus a starting point; `get_place` returns every "Shown" field of one place
- [x] Reads only the published data files. The build fails if either tool returns an Internal field. Tested
- [x] 20 filter combinations return the same places in the same order as the app
- [x] Limited to 60 requests a minute per client (strict since ticket 34)
- [x] A bad request returns a clear error
- [x] An AI assistant using only the connector correctly answers "aircon place under $20 nett near Telok Ayer that is open on Saturday"

## Comments

**24 December 2026: notes from ticket 17.** `connect` in `app/server/start.ts` finds addresses and the ways to stations, and `travel.ts` does the rest. The connector can call both. Cloudflare functions go in `app/functions`. Keep only finished values between requests there, never a promise, because one request cannot wait for another's. `/api/start` has no request limit: consider giving it the same one as the connector.

**24 December 2026: notes from ticket 18.** `findPlaces` in `app/src/find.ts` has every filter, sort and search, and uses nothing from the browser. Give it the places in the order of `places.json`, because that settles exact ties, and a journey for each from `travel.ts`. `spendUnder: 20` finds the bands up to "$10–20"; check that it is a multiple of 10. It has "open now" for a given time, but not "open on Saturday", which the assistant must read from the hours or needs a filter of its own.

**28 December 2026: notes from ticket 19.** For "aircon place", ask `findPlaces` for `aircon: ["Yes"]`, which finds Partial places too. Partial means an air-conditioned room and other seats, such as tables outside. When giving an answer, say if `aircon.source` is set: it is then only what is usual for the hawker centre or mall.

**28 December 2026: notes from ticket 20.** `cdcVouchers` in `Query` finds "On official list" and "Reviews say yes". Give each place's answer in words, so an assistant never reads "Not found on official list" as "Not accepted".

**28 December 2026: notes from ticket 21.** `get_place` returns `peak_times` as ticket 22 describes it. It has no filter. The tool's description must not call it live, or an assistant may answer "is it crowded now?" with it.

**29 December 2026: notes from ticket 26.** `dateNight: true` in `Query` finds only places with the tag. Untagged places are left out and never counted in `unknown`. The tools must not say that a place without the tag is unsuitable or was not assessed, so `get_place` should say nothing about date night when `date_night` is `null`, or its description must explain it as ticket 22 does.

**29 December 2026: notes from ticket 22.** `app/public/data/schema.json` describes every field, with its units and what null means, and `app/public/llms.txt` says how to read them. Use their words in the tools' descriptions, so the two never disagree. Three things an assistant could get wrong: `hours` are for the week they were collected in, so they can be holiday hours (the trial places' are for Christmas week, which matters for "open on Saturday"); a band from "From menu, no drink prices" or "From Google, charges unknown" must be given with its source; and prices with `estimated` need "est.". `mistakes` in `nettworth/public_schema.py` checks data against the schema. An address that does not exist on the site gives the app's page with status 200, so check that a data file is JSON before using it. Link to the connector from `llms.txt` once it is live.

**29 December 2026: built, and approved by the owner to go online.** The address is https://nett-worth.pages.dev/mcp. How to add it to Claude is in `CLAUDE.md` and `app/public/llms.txt`.

| Check | Result |
|---|---|
| 20 filter combinations, in the real app and in the connector (`app/e2e/mcp.spec.ts`) | Same places, order and number left out as unknown, in both engines |
| An Internal field added to each tool's answer in turn, then `npm run build` | The build failed both times |
| 65 requests at once in Cloudflare's local program | 60 answered, 5 refused |
| "aircon place under $20 nett near Telok Ayer that is open on Saturday" | Sonnet and Haiku both right, using 2 of the 10 AI calls allowed |

The question:

- **The right answer, worked out from the data first:** The Wired Monkey SG (2 min, $10–20 est., Saturday 08:30–14:00) and Gong He Guan (4 min, under $10, Saturday 10:30–22:30). Both have Partial aircon. Three more places match, but their spend is Unknown.
- **What they did:** each had only the connector's tools, made one `find_places` call with the right filters, and named both places. They said Partial, "est.", that 3 were left out as unknown, and that the hours may be holiday hours. The tools were not reworded afterwards.

Decisions:

- **MCP's official library, `@modelcontextprotocol/server`, not our own code.** The newest version of MCP (2026-07-28) has no sessions, and older ones start with a handshake. Assistants use both, and each has many small rules. The library answers both, keeps nothing between requests, and is 248 KB with everything else, where Cloudflare's free plan allows 3 MB. Cloudflare's own `agents` package wraps the same library in extras we do not need. `zod` checks what was asked.
- **Both a day filter and the hours.** `open_on` is a new filter in `find.ts` (`openOn`), which the app never sets. The shared rule then decides, places with Unknown hours are counted and not taken as closed, and the assistant need not read every place's hours. Each answer also has the hours, with the week they are from and a warning about holidays.
- **It reads the data files it was built with,** as `/api/start` does, so the site and connector always change together and it never fetches anything.
- **Unknown filter names are refused,** so a misspelled filter is an error, not a list that looks filtered. An address OneMap cannot search tells the assistant to start from a station.
- **Requests from web pages** are refused unless the page is on the app's own site, claude.ai or claude.com, as MCP's rules ask. Assistants that send no `Origin` are allowed.
- **`/api/start` now has the same limit,** 60 a minute, counted apart. The app asks it only when someone picks an address or their location.

What the limit does not stop:

- It is kept in memory. Each copy of the function counts apart, even in one location, and a restart forgets the count. See "Live" for how much gets through.
- People using claude.ai may reach the connector from the same few Anthropic addresses, so they may share one count.
- A start from an address makes several OneMap requests with the owner's login. One from a station makes none.

Surprises:

- **A way round the limit, found by a test.** Older versions of MCP let one request hold a list of calls, which would have counted as one. Lists are refused, and so are requests over 16 KB.
- **All 20 trial places have empty peak times,** so the check of real answers never sees one filled in. `mcp.test.ts` uses made-up ones.

Not verified:

- Claude's website and apps connecting to it. Claude Code does. If they send an `Origin` header from another site, it would get a 403: add that site to `CLAUDE` in `app/server/mcp.ts`.
- Processor time on Cloudflare, where the free plan allows 10 ms a request. On the owner's Mac it was under 1 ms with 20 places and under 4 ms with 200, but about 20 ms for the very first request after a start. Cloudflare says it tolerates an occasional one over.
- The user guide's length, because it was not opened in Word. It gained 2 sentences.

**29 December 2026: live, and the limit is looser than planned.**

- **Works:** both tools, an address start through OneMap, clear errors, and a 403 for other websites' pages. Claude Code, with Haiku and only the live connector, answered the test question correctly (AI call 3 of 10). The site works at phone size in both engines.
- **The limit is exact only on one connection:** 60 of 150 requests were answered. With a new connection for each, 331 of 400 were answered in 3 seconds, because Cloudflare spreads them over several copies of the function, and each counts apart. The local program runs one copy, so the test there could not show this.
- **What that risks:** someone determined could use up the free 100,000 requests a day for the server functions, or make many OneMap requests with the owner's login. `/api/start` had no limit at all before.
- **A tighter way:** Cloudflare's own rate limiter counts for all copies in one location. Its documents do not list it for Pages, so it would need a small separate Worker that the functions ask. The owner has not decided.

**29 December 2026: the limit is now strict,** thanks to ticket 34, which counts each client in one place: 60 of 400 requests were answered, twice, with a new connection for each. Processor time on Cloudflare was also measured there: usually 1 to 2 ms.
