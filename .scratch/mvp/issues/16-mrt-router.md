# 16. Build the MRT router

Status: ready-for-agent
Blocked by: 09
Slice: 2
Spec: `.scratch/mvp/spec.md`, section 6.11
Needs from owner: LTA DataMall key and OneMap account in `.env`

## What to build

Write the station graph and Dijkstra search, and produce the station-to-station table. Explain the code as it is written; the owner must be able to explain it.

## Acceptance criteria

- [ ] One node per station and line, with ride and transfer edges, covering MRT and LRT
- [ ] Ride times are fetched from OneMap once per neighbouring pair and saved
- [ ] Transfers default to 4 minutes and can be set per interchange; waiting is 3 minutes per train boarded
- [ ] Starting at an interchange tries every line there with no transfer charged
- [ ] Hand-made networks with known shortest routes pass, including interchanges and unreachable stations
- [ ] The table holds whole minutes, builds in under 5 seconds excluding OneMap requests, and is under 100 KB when downloaded
- [ ] On 100 random pairs, at least 90% are within 5 minutes of OneMap's rail-only time for a weekday 12:00 departure

## Comments

**24 December 2026: note from ticket 09.** Whether OneMap returns usable ride times for neighbouring stations is still unverified. Check it before building the rest.

**24 December 2026: notes from ticket 13.** OneMap's search now needs a login. `connect` in `nettworth/postal_codes.py` gets a token from `ONEMAP_EMAIL` and `ONEMAP_PASSWORD` in `.env`. It works with the owner's account (24 December 2026).
