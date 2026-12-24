# MRT router

Written by `make stations-check`. Compares 200 random pairs of stations with OneMap, leaving at 12:00 on Wednesday 30 December 2026. Both include our wait for their first train, which depends on its line. Neither includes walking to the first station or from the last. 0 pairs were replaced because OneMap had no train for them.

**Failed:** 194 of 200 are within 5 minutes of OneMap's fastest. The pass mark is 98%.

Against OneMap's own answers alone, 162 of 200 are. Those are not always its fastest: it may suggest changing trains where staying on one is quicker. So where the router is over 5 minutes faster, OneMap is also asked for each train, change and walk on the router's route, and the faster of its two times is used.

Pairs with Teck Lee are left out, because OneMap's trains do not stop there. Its time for a change of trains is taken from up to 8 stops either side, if it goes another way from closer. Both rules help the score. Some of the router's journeys start or end with a walk of up to 12 minutes to another station, and a few are only that walk.

**Earlier scores.** On 24 December 2026 the router got 88 of 100 against OneMap's own answers alone, which failed a mark of 90%. The owner then agreed to use OneMap's fastest, and it got 95 of 100. The owner asked for 98%, so the router was improved using other pairs: ride times for each direction, a wait for each line, and walks to and from stations nearby. The two rules about Teck Lee and changes of trains were added then too. On 200 new pairs it got 197.

**Walks between trains.** Since then, they are ones people have timed on foot, from `mrt_transfers.yaml`, instead of OneMap's. At Caldecott, Chinatown, Expo, Marina Bay and Outram Park the two differ by over 2 minutes, so some of the differences below may be OneMap's mistake. The pairs of this score were first drawn after that change.

Half are within 1.4 minutes. In the middle, the router is -0.2 minutes from OneMap (plus means slower).

Over 5 minutes from OneMap's own answer, in minutes:

| Journey | Router | OneMap's answer | OneMap on the router's route | Result |
|---|---|---|---|---|
| Tanjong Katong to HarbourFront | 29 | 45 | Not timed | Too far |
| Telok Blangah to Bayshore | 41 | 53 | Not timed | Too far |
| Katong Park to Kent Ridge | 38 | 50 | Not timed | Too far |
| Orchard Boulevard to Geylang Bahru | 34 | 45 | 41 | Too far |
| Bright Hill to Tongkang | 51 | 45 | Not timed | Too far |
| Farrer Park to Napier | 23 | 29 | 28 | Too far |
| Gardens by the Bay to Mountbatten | 22 | 37 | 27 | Close |
| Siglap to Cantonment | 32 | 48 | 36 | Close |
| Punggol Coast to Tuas Link | 86 | 95 | 82 | Close |
| Bayshore to Renjong | 70 | 83 | 74 | Close |
| Maxwell to Holland Village | 29 | 35 | 25 | Close |
| Soo Teck to Petir | 71 | 77 | 75 | Close |
| Thanggam to Shenton Way | 52 | 64 | 56 | Close |
| Bayshore to Canberra | 69 | 80 | 73 | Close |
| Khatib to Ubi | 38 | 52 | 41 | Close |
| Yio Chu Kang to Expo | 51 | 58 | 54 | Close |
| Rumbia to Tiong Bahru | 47 | 56 | 50 | Close |
| Punggol Point to Siglap | 72 | 84 | 75 | Close |
| Farrer Park to Buona Vista | 28 | 33 | 31 | Close |
| Upper Changi to Nicoll Highway | 33 | 44 | 35 | Close |
| Rumbia to Bras Basah | 40 | 46 | 42 | Close |
| Cove to Buona Vista | 50 | 61 | 48 | Close |
| Tanjong Rhu to Ang Mo Kio | 40 | 48 | 42 | Close |
| Jurong East to Clarke Quay | 33 | 42 | 35 | Close |
| Senja to Simei | 66 | 79 | 67 | Close |
| Yishun to Mountbatten | 40 | 51 | 41 | Close |
| Orchard Boulevard to Botanic Gardens | 15 | 22 | 16 | Close |
| Punggol Point to one-north | 53 | 61 | 52 | Close |
| Newton to Katong Park | 31 | 38 | 32 | Close |
| Riviera to Yew Tee | 81 | 95 | 81 | Close |
| Compassvale to Telok Ayer | 42 | 48 | 42 | Close |
| Napier to Marina Bay | 16 | 24 | 16 | Close |
| Gul Circle to Telok Ayer | 53 | 61 | 53 | Close |
| Buangkok to South View | 66 | 81 | 66 | Close |
| Bangkit to Bayshore | 76 | 82 | 76 | Close |
| Dhoby Ghaut to Maxwell | 14 | 19 | 14 | Close |
| Woodlands North to Bukit Panjang | 38 | 63 | 38 | Close |
| Bartley to Fajar | 59 | 70 | 59 | Close |
