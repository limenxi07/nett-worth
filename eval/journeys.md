# Whole journeys

Written by `make journeys-check`. Compares 100 random journeys to places in the app with OneMap's public transport, leaving at 12:00 on Wednesday 30 December 2026. Both times start at 12:00, so both include the wait for the first bus or train. The app has 20 places, so some are used more than once. Each journey starts at a random spot up to about 780 m north or south, and 780 m east or west, of a random MRT or LRT station. 0 were replaced because OneMap had no journey, such as from a spot in the sea.

**Passed:** 94 of 100 are within 10 minutes of OneMap's fastest. The pass mark is 80%.

72 are within 5 minutes. Half are within 2.8 minutes. In the middle, the app is -2.3 minutes from OneMap (plus means the app says it takes longer). The app found no way for 0.

**What this does not show.** The app also asks OneMap for the way to the first station and the walk from the last, so this tests the train times and how the parts are put together, not whether OneMap is right. Starts far from any station are not tested. The app looks for the best pair of stations, so it can miss a faster direct bus.

Over 5 minutes from OneMap, in whole minutes. A difference of 10 that is marked Too far is just over 10:

| Near | To | App | OneMap | Difference | The app's way | OneMap's rides | Result |
|---|---|---|---|---|---|---|---|
| Gul Circle | Group Therapy Coffee - Cross Street Exchange | 55 | 72 | -17 | 3 min walk to Gul Circle → Chinatown, then 3 min walk | bus 192, train EW, bus 124 | Too far |
| Woodlands North | Lin Da Ma @ Amoy Street Food Centre | 57 | 69 | -12 | 3 min walk to Woodlands North → Maxwell, then 7 min walk | train TE | Too far |
| Serangoon | Tian Tian Hainanese Chicken Rice | 34 | 45 | -11 | 9 min by public transport to Serangoon → Chinatown, then 6 min walk | bus 70M, train EW, bus 145 | Too far |
| Katong Park | Uncle Louis Famous Chicken Rice Maxwell Food Centre | 21 | 32 | -11 | 3 min walk to Katong Park → Maxwell, then 2 min walk | train TE | Too far |
| Keppel | Shukuu Japanese Izakaya and Bar | 40 | 30 | +10 | 21 min by public transport to Cantonment → Telok Ayer, then 4 min walk | bus 167 | Too far |
| Little India | Fortuna - Italian Pizza & Pasta Restaurant | 28 | 38 | -10 | 5 min walk to Farrer Park → Maxwell, then 5 min walk | train NE, train CC, bus 145 | Too far |
| Marina South Pier | James’ Quesadillas & Brunch | 26 | 36 | -10 | 12 min by public transport to Marina Bay → Maxwell, then 7 min walk | bus 400 | Close |
| Marine Terrace | Lao Ban Soya Beancurd | 36 | 46 | -10 | 12 min walk to Marine Terrace → Maxwell, then 1 min walk | train TE | Close |
| Botanic Gardens | Uncle Louis Famous Chicken Rice Maxwell Food Centre | 36 | 45 | -9 | 9 min walk to Tan Kah Kee → Maxwell, then 2 min walk | train DT | Close |
| Botanic Gardens | Bar-Roque Grill | 35 | 44 | -9 | 6 min walk to Botanic Gardens → Tanjong Pagar, then 4 min walk | train DT, train EW | Close |
| Dakota | ICE&TIME / 冰语时光 (Best Kakigori) | 33 | 41 | -8 | 12 min walk to Katong Park → Maxwell, then 5 min walk | bus 14A, bus 61 | Close |
| Woodlands South | Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 61 | 69 | -8 | 7 min walk to Woodlands → Telok Ayer, then 3 min walk | train TE | Close |
| Bras Basah | Petite Krumbs | 29 | 22 | +7 | 10 min walk to Fort Canning → Maxwell, then 7 min walk | train DT | Close |
| Bright Hill | 日日茶 Ri Ri Cha | 41 | 48 | -7 | 11 min walk to Bright Hill → Maxwell, then 3 min walk | bus 130, bus 410G, train TE | Close |
| Bukit Batok | Gong He Guan | 46 | 53 | -7 | 14 min by public transport to Jurong East → Chinatown, then under 1 min walk | bus 870, train EW, bus 186 | Close |
| Telok Ayer | Ah Zhong Roasted Delights | 9 | 16 | -7 | 1 min walk to Marina Bay → Maxwell, then 1 min walk | train TE | Close |
| Bukit Batok | Tian Tian Hainanese Chicken Rice | 47 | 53 | -6 | 8 min walk to Bukit Batok → Maxwell, then 2 min walk | bus 177, train NS, train EW | Close |
| Bukit Gombak | Gong He Guan | 47 | 53 | -6 | 6 min walk to Bukit Gombak → Chinatown, then under 1 min walk | train NS, train EW, bus 186 | Close |
| Lavender | Rojak · Popiah & Cockle (#01-56) | 23 | 29 | -6 | 7 min walk to Bendemeer → Chinatown, then 6 min walk | bus 961M, bus 80 | Close |
| Thanggam | Gong He Guan | 43 | 49 | -6 | 2 min walk to Fernvale → Chinatown, then under 1 min walk | train SW, train NE | Close |
| Punggol Coast | Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 47 | 53 | -6 | 9 min walk to Punggol Coast → Chinatown, then 4 min walk | train NE | Close |
| Simei | ICE&TIME / 冰语时光 (Best Kakigori) | 56 | 50 | +6 | 11 min walk to Upper Changi → Maxwell, then 5 min walk | train EW | Close |
| Bras Basah | The Wired Monkey SG (The Hole) | 29 | 23 | +6 | 15 min walk to Dhoby Ghaut → Raffles Place, then 7 min walk | train DT | Close |
| Siglap | Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 48 | 54 | -6 | 13 min walk to Siglap → Telok Ayer, then 3 min walk | train TE | Close |
| Caldecott | nesuto @ Tanjong Pagar | 30 | 36 | -6 | 5 min walk to Caldecott → Maxwell, then 4 min walk | train TE | Close |
| Aljunied | Rojak · Popiah & Cockle (#01-56) | 27 | 32 | -5 | 7 min by public transport to Mattar → Chinatown, then 6 min walk | bus 40, train EW, train TE | Close |
| Somerset | Rojak · Popiah & Cockle (#01-56) | 15 | 20 | -5 | 2 min walk to Dhoby Ghaut → Chinatown, then 6 min walk | train NE | Close |
| Marina Bay | Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 18 | 23 | -5 | 3 min walk to Prince Edward Road → Telok Ayer, then 3 min walk | bus 130 | Close |
