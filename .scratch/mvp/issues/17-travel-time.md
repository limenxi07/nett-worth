# 17. Show travel time from a starting point

Status: ready-for-agent
Blocked by: 10, 13, 16
Slice: 2
Spec: `.scratch/mvp/spec.md`, story 1, 6.3
Needs from owner: OneMap credentials in the hosting settings

## What to build

Add travel time to every place, using one live server function for the start of the journey and stored times for the rest.

## Acceptance criteria

- [ ] Opens with results from Raffles Place MRT
- [ ] Accepts an address, postal code, MRT/LRT station or device location
- [ ] Tries the 2 nearest stations at each end and uses the fastest of the 4 combinations. Unit tested
- [ ] Shows total minutes and the route, e.g. "Bedok → Tanjong Pagar, then 4 min walk"
- [ ] Shows each place's nearest station and walking minutes
- [ ] Shows the direct walk when the place is within 1.5 km and walking is faster
- [ ] If OneMap fails, shows a distance-based time labelled "rough estimate"
- [ ] Links to public transport directions in Google Maps
- [ ] OneMap credentials never reach the browser
- [ ] Sorting 200 places takes under 50 ms on a mid-range phone after the OneMap answers arrive

## Comments

**24 December 2026: notes from ticket 13.** OneMap's search now needs a login, so the server function needs `ONEMAP_EMAIL` and `ONEMAP_PASSWORD` as Cloudflare secrets. See `connect` in `nettworth/postal_codes.py`, which works with the owner's account (24 December 2026).

**24 December 2026: notes from ticket 14.** Once a new field is shown, add it to `CORRECTABLE` in `nettworth/overrides.py`, so that the owner can correct it, and take it out of `not_yet` in `test_every_field_the_app_shows_can_be_corrected`.
