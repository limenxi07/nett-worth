# MRT router

Written by `make stations-check`. Compares 200 random pairs of stations with OneMap, leaving at 12:00 on Wednesday 30 December 2026. Both include our wait for their first train, which depends on its line. Neither includes walking to the first station or from the last. 0 pairs were replaced because OneMap had no train for them.

**Passed:** 197 of 200 are within 5 minutes of OneMap's fastest. The pass mark is 98%.

Against OneMap's own answers alone, 177 of 200 are. Those are not always its fastest: it may suggest changing trains where staying on one is quicker. So where the router is over 5 minutes faster, OneMap is also asked for each train, change and walk on the router's route, and the faster of its two times is used.

Pairs with Teck Lee are left out, because OneMap's trains do not stop there. Its time for a change of trains is taken from up to 8 stops either side, if it goes another way from closer. Both rules help the score. Some of the router's journeys start or end with a walk of up to 12 minutes to another station, and a few are only that walk.

**Earlier scores.** On 24 December 2026 the router got 88 of 100 against OneMap's own answers alone, which failed a mark of 90%. The owner then agreed to use OneMap's fastest, and it got 95 of 100. The owner asked for 98%, so the router was improved using other pairs: ride times for each direction, a wait for each line, and walks to and from stations nearby. The two rules about Teck Lee and changes of trains were added then too. The pairs of this score were first drawn after all of that.

Half are within 1.0 minutes. In the middle, the router is +0.2 minutes from OneMap (plus means slower).

Over 5 minutes from OneMap's own answer, in minutes:

| Journey | Router | OneMap's answer | OneMap on the router's route | Result |
|---|---|---|---|---|
| Orchard Boulevard to Somerset | 14 | 29 | Not timed | Too far |
| Katong Park to Dakota | 36 | 23 | Not timed | Too far |
| Keppel to Compassvale | 52 | 45 | Not timed | Too far |
| Fernvale to Gul Circle | 85 | 97 | 82 | Close |
| Kangkar to Commonwealth | 57 | 67 | 54 | Close |
| Potong Pasir to Senja | 49 | 54 | 52 | Close |
| Hougang to Tuas Link | 75 | 85 | 73 | Close |
| Tongkang to Tuas West Road | 87 | 97 | 85 | Close |
| Bras Basah to Teck Whye | 52 | 58 | 50 | Close |
| Kangkar to Buona Vista | 50 | 61 | 48 | Close |
| Kovan to Jurong East | 47 | 59 | 45 | Close |
| Canberra to Esplanade | 43 | 52 | 45 | Close |
| Cove to Marina Bay | 48 | 54 | 46 | Close |
| Fajar to Novena | 44 | 65 | 45 | Close |
| Marine Terrace to Hillview | 56 | 62 | 57 | Close |
| Botanic Gardens to Siglap | 45 | 52 | 46 | Close |
| Pasir Ris to Upper Thomson | 53 | 64 | 52 | Close |
| Dhoby Ghaut to Segar | 48 | 64 | 49 | Close |
| Ubi to Maxwell | 25 | 45 | 25 | Close |
| Maxwell to Chinatown | 7 | 17 | 7 | Close |
| Marymount to Jelapang | 47 | 58 | 47 | Close |
| Chinese Garden to Woodlands North | 44 | 73 | 44 | Close |
| Outram Park to Bedok North | 32 | 44 | 32 | Close |
