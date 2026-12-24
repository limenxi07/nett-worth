# MRT router

Written by `make stations-check`. Compares 100 random pairs of stations with OneMap's fastest answer by train, leaving at 12:00 on Wednesday 30 December 2026. Both include the same wait for the first train. Neither includes walking to the first station or from the last.

**Failed:** 88 of 100 are within 5 minutes. The pass mark is 90%.

Half are within 1.1 minutes. In the middle, the router is -0.2 minutes from OneMap (plus means slower).

| Over 5 minutes apart | Router | OneMap |
|---|---|---|
| Petir to Dhoby Ghaut | 41 | 67 |
| Punggol Coast to Bendemeer | 39 | 52 |
| Damai to Buona Vista | 48 | 59 |
| Great World to Bras Basah | 21 | 32 |
| Renjong to Jurong East | 61 | 71 |
| Tanjong Katong to Bukit Panjang | 54 | 63 |
| Novena to Katong Park | 32 | 39 |
| Jalan Besar to Jelapang | 52 | 46 |
| Springleaf to Riviera | 57 | 63 |
| Tampines West to Tanjong Pagar | 39 | 45 |
| Raffles Place to Pasir Panjang | 27 | 22 |
| Tampines East to Commonwealth | 55 | 60 |
