# MRT router

Written by `make stations-check`. Compares 100 random pairs of stations with OneMap, leaving at 12:00 on Wednesday 30 December 2026. Both include the same wait for the first train. Neither includes walking to the first station or from the last. 0 pairs were replaced because OneMap had no train for them.

**Passed:** 95 of 100 are within 5 minutes of OneMap's fastest. The pass mark is 90%.

Against OneMap's own answers alone, 80 of 100 are. Those are not always its fastest: it may suggest changing trains where staying on one is quicker. So where the router is over 5 minutes faster, OneMap is also asked for each train and change on the router's route, and the faster of its two times is used.

**This rule was changed after a first score.** On 24 December 2026 the router got 88 of 100 against OneMap's own answers alone, which failed. The owner then agreed to the rule above. The pairs below were drawn afterwards.

Half are within 1.0 minutes. In the middle, the router is -0.3 minutes from OneMap (plus means slower).

Over 5 minutes from OneMap's own answer, in minutes:

| Journey | Router | OneMap's answer | OneMap on the router's route | Result |
|---|---|---|---|---|
| Havelock to HarbourFront | 17 | 30 | Not timed | Too far |
| Kallang to Senja | 48 | 61 | Not timed | Too far |
| Teck Lee to Cashew | 60 | 68 | Not timed | Too far |
| Nibong to Jelapang | 73 | 79 | 80 | Too far |
| Kangkar to Pasir Panjang | 56 | 50 | Not timed | Too far |
| Soo Teck to Promenade | 42 | 59 | 46 | Close |
| Kovan to South View | 57 | 75 | 61 | Close |
| Compassvale to Jurong East | 61 | 71 | 58 | Close |
| Ranggung to Choa Chu Kang | 73 | 83 | 76 | Close |
| Somerset to Keat Hong | 43 | 57 | 44 | Close |
| Bayshore to Fort Canning | 45 | 63 | 44 | Close |
| Kranji to Samudera | 73 | 91 | 74 | Close |
| Marsiling to Simei | 70 | 75 | 69 | Close |
| Springleaf to Paya Lebar | 38 | 53 | 39 | Close |
| Nibong to Jalan Besar | 48 | 58 | 49 | Close |
| Dover to Bishan | 26 | 41 | 27 | Close |
| Newton to Bayshore | 42 | 49 | 43 | Close |
| MacPherson to Tampines | 16 | 25 | 16 | Close |
| Kaki Bukit to Holland Village | 37 | 52 | 37 | Close |
| Bedok North to Mayflower | 40 | 55 | 40 | Close |
