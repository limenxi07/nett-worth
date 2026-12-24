# 17. Show travel time from a starting point

Status: ready-for-agent
Blocked by: 10, 13, 16
Slice: 2
Spec: `.scratch/mvp/spec.md`, story 1, 6.3
Needs from owner: OneMap credentials in the hosting settings

## What to build

Add travel time to every place, using one live server function for the start of the journey and stored times for the rest.

## Acceptance criteria

- [x] Opens with results from Raffles Place MRT
- [ ] Accepts an address, postal code, MRT/LRT station or device location
- [x] Tries the 2 nearest stations at each end and uses the fastest of the 4 combinations. Unit tested
- [x] Shows total minutes and the route, e.g. "Bedok → Tanjong Pagar, then 4 min walk"
- [x] Shows each place's nearest station and walking minutes
- [x] Shows the direct walk when the place is within 1.5 km and walking is faster
- [x] If OneMap fails, shows a distance-based time labelled "rough estimate"
- [x] Links to public transport directions in Google Maps
- [x] OneMap credentials never reach the browser
- [x] Sorting 200 places takes under 50 ms on a mid-range phone after the OneMap answers arrive

## Comments

**24 December 2026: notes from ticket 13.** OneMap's search now needs a login, so the server function needs `ONEMAP_EMAIL` and `ONEMAP_PASSWORD` as Cloudflare secrets. See `connect` in `nettworth/postal_codes.py`, which works with the owner's account (24 December 2026).

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.

**24 December 2026: notes from ticket 16.** `app/public/data/stations.json` has `stations` (name, lat, lon) and `minutes`, where `minutes[a][b]` is the time from the station at position a to the one at b.

- Each time already includes a wait for every train, the first one too: 3 to 5.5 minutes, by line. It has no walking between a station and the place or starting point.
- A time can include a walk of up to 12 minutes at the start or end to a station nearby, or be only that walk (69 of 33,672 journeys). Raffles Place to Telok Ayer is such a walk. The table does not say which, so do not call every time a train ride.
- `minutes[a][b]` and `minutes[b][a]` can differ, because OneMap's trains take longer one way on some lines.
- A station is 0 minutes from itself. `null` would mean there is no way there, but every pair has a time today.
- An interchange has one location, of its first line in `mrt.yaml`. Platforms can be far apart: Tampines's two are a 6-minute walk.
- `nettworth/onemap.py` has the sign-in, search and train journeys. OneMap refuses more than about 4 questions a second, which limits the live server function too.
- OneMap's own answer is not always its fastest, so expect the same in the 100 whole journeys of spec section 8.2.

**24 December 2026: built and tested. Only the OneMap login on Cloudflare is missing, which the owner sets.** Until then the live app has every time from a station, but cannot search addresses, and a device location gives a "rough estimate". The unticked criterion works on this Mac in Cloudflare's own runtime with the real OneMap. Tick it once it works live.

- **To finish:** the owner runs `grep '^ONEMAP_' .env | npx -y wrangler@4 pages secret bulk --project-name nett-worth`. Then run `make deploy`, because secrets apply only to a new deployment, and search an address on the live site.
- **How it works:** `make walks` stores OneMap's walk to each place from its 2 nearest stations (`nettworth/station_walks.py`), and `make refresh` does the same. `app/src/travel.ts` works out journeys. `app/server/start.ts` finds addresses and times the way to the nearest stations, and Cloudflare runs it at `/api/start`.
- **Speed:** sorting 200 places took 3 to 6 ms in Chrome slowed down 6 times. The limit is 50 ms. Not measured on a real phone. The server function answers in 0.1 to 0.5 seconds.
- **Accuracy, a first look:** 39 of 40 random journeys were within 10 minutes of OneMap's public transport, and 32 within 5. The middle one was 1.7 minutes faster. These are not the 100 journeys of spec 8.2, which ticket 24 does.
- **Credentials:** neither the login nor its names are in the built files. Error messages do not have them. Tested.

Decisions the spec left open, for the owner to confirm:

- **Starting at a station uses only that station,** with no question to OneMap, because the table already allows walks to stations nearby. So the app opens even if OneMap is down.
- **Buses are for a weekday at noon,** not now, to match the train table. The app says so.
- **A direct walk's time is estimated,** because timing it would need a question for every place. For 20 places from Raffles Place it was within 4 minutes of OneMap's, and usually shorter. So a walk can be shown where the train is a little faster. It is labelled "time estimated".
- **The "rough estimate" replaces only the parts OneMap did not give.** The train part still comes from the table. A straight line all the way from Bedok would say over 3 hours.
- **The list is sorted by travel time.** Ticket 18 adds the other sorts.
- **"Places to eat in the CBD" is now under the app's name,** in smaller text, to make room for the starting point on a phone. It was first removed, and the owner asked for it back.

Surprises:

- OneMap finds "703 Bedok Reservoir Road" but nothing for "Blk 703", a unit number, a comma or "S(048616)". The server function rewrites those.
- OneMap answered 12 questions at once, more than the 4 a second noted in ticket 16. If it refuses, the server function asks once more after a second.
- `wrangler pages dev` ignores `--env-file`, so it had no login at first.

Review: two reviews found five bugs, all fixed. Four have tests: a walk from the place's own station could hide a faster train, a location abroad gave absurd times, "Bedok MRT" with Enter searched addresses, and one missing walk lost the other. The fifth is that iPhones from before 2024 could not have searched. It is not tested on one.

Known limits:

- An interchange has one location for the start of a journey, so a start by the far platform of Tampines can be about 6 minutes out. A place's own stations use the closest platform.
- If the owner corrects a place's location while `make refresh` runs, its walks are missing until `make walks` and `make places`. The app says "rough estimate" and the build warns.
- `/api/start` has no limit on requests, so someone could use up the owner's OneMap allowance. Addresses would then stop working, but stations would not.
