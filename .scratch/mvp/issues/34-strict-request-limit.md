# 34. Make the request limit strict

Status: ready-for-agent
Blocked by: 23
Slice: 4
Spec: `.scratch/mvp/spec.md`, section 6.14
Needs from owner: None

## What to build

Cloudflare runs many copies of a server function, and each counts requests by itself. Opening a new connection for each request got 331 of 400 through a limit of 60 (ticket 23). Count each client in one place, for the connector, address search and, once ticket 29 is live, the report form. It must stay free.

## Acceptance criteria

- [ ] The connector and `/api/start` each allow a client 60 requests in any 60 seconds, however many connections it opens. Tested on the live site
- [ ] The report form can use the same limit, with its own numbers
- [ ] If the shared count cannot be reached, the site still works, with the count each copy keeps
- [ ] No address of a visitor is written down, and a client's count is deleted soon after it is no longer needed
- [ ] `make deploy` puts the counter online too, and the OneMap login still works afterwards

## Comments

**29 December 2026: built.**

- **How:** a "Durable Object" is a small program with its own storage, of which Cloudflare runs only one for each name in the whole world. There is one for each client and use, in `app/limiter`. Every copy of a server function asks it.
- **Why not Cloudflare's own rate limiter,** which was suggested after ticket 23: its documents say each copy checks a local count and shares it in the background, so quick bursts still get past. They name Durable Objects for a strict limit.
- **Why a Worker of its own:** Pages cannot hold a Durable Object, only ask one. It has no address on the internet.
- **Free:** 100,000 requests a day, the same as the server functions. Each asks it once at most, so it will not run out much before they do.
- **Why it writes to storage:** Cloudflare can drop a Durable Object from memory after 10 seconds without a request, which would forget the count.
- **If it fails,** each copy counts by itself, as before. A looser limit is better than a broken site.

Surprises, both found only by running it in Cloudflare's local program:

- Cloudflare stores a Durable Object's name with its alarm, and the name had the client's address in it. It is now found by its ID, a scrambled number, which has no name. A search of the local storage found no address, and the count was gone after a minute.
- A Worker needs a default handler to start, even if nothing can reach it.

Settings: `app/wrangler.jsonc` now holds the app's Cloudflare settings and wins over the dashboard. The live settings were downloaded first, and had only the name and a compatibility date, which is kept.
