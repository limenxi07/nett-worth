# MRT router

Written by `make stations-check`. Compares 100 random pairs of stations with OneMap, leaving at 12:00 on Wednesday 30 December 2026. Both include the same wait for the first train. Neither includes walking to the first station or from the last.

**Passed:** 98 of 100 are within 5 minutes of OneMap's fastest. The pass mark is 90%.

Against OneMap's own answers alone, 88 of 100 are. Those are not always its fastest: it may suggest changing trains where staying on one is quicker. So where the router is over 5 minutes faster, the router's route is timed with OneMap's trains too, and the faster of the two is used. The walks and waits between those trains are the router's own.

Half are within 0.9 minutes. In the middle, the router is +0.0 minutes from OneMap (plus means slower).

Over 5 minutes from OneMap's own answer, in minutes:

| Journey | Router | OneMap's answer | OneMap's trains, router's route | Result |
|---|---|---|---|---|
| Jalan Besar to Jelapang | 52 | 46 | Not timed | Too far |
| Raffles Place to Pasir Panjang | 27 | 22 | Not timed | Too far |
| Tanjong Katong to Bukit Panjang | 54 | 63 | 57 | Close |
| Tampines East to Commonwealth | 55 | 60 | 54 | Close |
| Tampines West to Tanjong Pagar | 39 | 45 | 38 | Close |
| Novena to Katong Park | 32 | 39 | 32 | Close |
| Damai to Buona Vista | 48 | 59 | 48 | Close |
| Springleaf to Riviera | 57 | 63 | 57 | Close |
| Petir to Dhoby Ghaut | 41 | 67 | 41 | Close |
| Renjong to Jurong East | 61 | 71 | 61 | Close |
| Punggol Coast to Bendemeer | 39 | 52 | 39 | Close |
| Great World to Bras Basah | 21 | 32 | 21 | Close |
