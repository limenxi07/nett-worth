# 16. Build the MRT router

Status: done
Blocked by: 09
Slice: 2
Spec: `.scratch/mvp/spec.md`, section 6.11
Needs from owner: OneMap account in `.env`

## What to build

Write the station graph and Dijkstra search, and produce the station-to-station table. Explain the code as it is written; the owner must be able to explain it.

## Acceptance criteria

- [x] One node per station and line, with ride and transfer edges, covering MRT and LRT
- [x] Ride times are fetched from OneMap once per neighbouring pair and saved
- [x] Transfers default to 4 minutes and can be set per interchange (or for two of its lines); waiting is 3 to 5.5 minutes per train boarded, set by line (it was 3 for every line; changed on 24 December 2026, see Comments)
- [x] Starting at an interchange tries every line there with no transfer charged
- [x] Hand-made networks with known shortest routes pass, including interchanges and unreachable stations
- [x] The table holds whole minutes, builds in under 5 seconds excluding OneMap requests, and is under 100 KB when downloaded
- [x] On 200 random pairs, at least 98% are within 5 minutes of OneMap's fastest rail-only time for a weekday 12:00 departure (the owner changed the comparison, then raised it from 90%, on 24 December 2026, see Comments)
- [x] The ride times set by hand are listed in `make review`, where the owner can confirm or correct them. Tested (added by the owner on 24 December 2026)

## Comments

**24 December 2026: note from ticket 09.** Whether OneMap returns usable ride times for neighbouring stations is still unverified. Check it before building the rest.

**24 December 2026: notes from ticket 13.** OneMap's search now needs a login. `connect` in `nettworth/postal_codes.py` gets a token from `ONEMAP_EMAIL` and `ONEMAP_PASSWORD` in `.env`. It works with the owner's account (24 December 2026).

**24 December 2026: built.** `mrt.yaml` has the lines and settings, `mrt_times.json` what OneMap gave, and `app/public/data/stations.json` the table. How it works is explained at the top of `nettworth/mrt_router.py`.

- **Results:** 184 stations. The table takes under 1 second to build and is 26 KB when downloaded. 95 of 100 kept-aside pairs are within 5 minutes of OneMap's fastest (`eval/mrt.md`), and 98 of 100 tuning pairs.
- **OneMap's ride times are usable.** About 420 requests, once. It refuses (error 429) if asked much more than 4 times a second, so `nettworth/onemap.py` now spaces them out. `make refresh` uses it too: its 200 postal codes might have been refused, and now take about 50 seconds the first time.
- **Station locations come from OneMap, not LTA DataMall.** OneMap has them with line codes, and there was no LTA key in `.env`.
- **Five rides are set by hand** in `mrt.yaml`, each with its reason. OneMap has no time for Gul Circle to Tuas Crescent, puts Canberra 0 seconds from Sembawang, and has trains pass Teck Lee, which opened in 2024.
- **Surprise: OneMap's answer is often not the fastest.** The first router got 88 of 100 against OneMap's own answers, under the 90 mark. For Springleaf to Marina Bay, OneMap suggests two changes, when one direct train is 8 minutes quicker. The owner chose to compare with OneMap's fastest instead: its own answer, or its time for the router's route where the router is over 5 minutes faster. `eval/mrt.md` shows both scores, 95 and 80.
- **The review found four mistakes, now fixed:**
  - The first version of that check used the router's own walks and waits, so it could not notice if they were too short. Now each train and change is OneMap's. With every transfer walk set to 0 on purpose, the score drops to 58, where the first version gave 100.
  - The router let trains from Dhoby Ghaut run straight to Bayfront, and Bukit Panjang LRT trains cross their loop. OneMap has no such trains.
  - Marina Bay and Outram Park used one average walk, which made Raffles Place to Shenton Way too quick. Two pairs of lines now have their own.
  - Answers were lost if OneMap failed part-way, and a wrong password was tried several times.
- **The final pairs were drawn again after those fixes,** because the first ones had been looked at. The 80 is lower than the 88 because the pairs are different.
- **What the check cannot catch:** the wait for the first train, which is the same 3 minutes on both sides. OneMap's waits after a transfer averaged 3.5 minutes.
- **Tried and dropped: measuring from 12:00 until arrival.** It mostly tested when the next train happened to leave. OneMap has Thomson-East Coast trains 15 minutes apart at noon.
- **Transfer walks are only as good as OneMap's.** Its 1 minute at Outram Park between the East West and Thomson-East Coast lines looks short. HarbourFront and Sengkang keep the usual 4, because OneMap has no walk there. At Marina Bay it gave none between the North South and Thomson-East Coast lines, so that uses the Circle Line's 9.
- **Still to do:** Bedok South, Xilin and Sungei Bedok open on 26 December 2026. OneMap has no trains for them yet, not even for January. Add them to `mrt.yaml` when it does, then run `make stations`. Until then the app will not know them.
- **Not verified:** any time against a real journey.

**24 December 2026: note from ticket 30.** That ticket replaces the walks between trains below, including the estimates for HarbourFront and Sengkang, with ones people have timed.

**24 December 2026: improved, because the owner asked for 98%.** Where this differs from the notes above, this is right.

- **Result:** 197 of 200 new kept-aside pairs (98.5%) are within 5 minutes of OneMap's fastest, and half are within 1 minute. 177 (88.5%) are against OneMap's own answers alone. They were drawn once, after the last change. On 550 practice pairs it was 543 (98.7%), so another draw could land just under or over 98%.
- **What was wrong in the router:**
  - It took a ride to be as long one way as the other. OneMap's trains are not: Bukit Panjang to Hume is 297 seconds out and 447 back. Each direction is now asked for.
  - It waited 3 minutes for every train. Each line now has the average from OneMap's answers, 3 to 5.5.
  - It could not walk to a station nearby, as OneMap does. It now can at the start or end, for up to 12 minutes.
- **What was wrong in the check:** it asked OneMap about a change of trains only from one stop either side, where OneMap often goes another way, so right answers were marked "Not timed". It now tries up to 8 stops. Pairs with Teck Lee are left out, because OneMap's trains do not stop there. Both rules help the score, and the owner has not been asked about them.
- **The review found, now fixed:** the check timed walks between stations with the router's own saved times, so it now asks OneMap again; the wait at a platform two lines share could be the other line's; an answer about a ride could be half saved; and a ride named the other way round could stop the review screen opening. The same 200 pairs were then scored again.
- **The check still catches mistakes:** with every transfer walk set to 0, it gives 77 of 100.
- **Tried and dropped: walking to another station between two trains.** It made some journeys up to 20 minutes faster than OneMap's. OneMap almost never does this, and street walks leave out getting between platform and exit.
- **HarbourFront and Sengkang are estimates.** OneMap has no walk between their lines, and none was found published. Both use 3 minutes, the middle of the 23 interchanges that have a walk. Setting them to 0 would match OneMap better, but would be wrong for people. They cause about half of the remaining practice misses.
- **Hand-set rides** moved from `mrt.yaml` to `mrt_by_hand.yaml`, so that the review screen can save answers there. An answer wins, and is used in both directions. It is listed again if the time worked out for it changes.
