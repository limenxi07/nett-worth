# Answers

For the owner only. Testers must not see this.

Worked out from `app/public/data/places.json` on 29 December 2026, when it was the same as the file on the live site. None of the answers depends on the day or time. If the data changes, check the last column again before a test.

"Finished" means the tester gave an accepted answer without help. If they gave a wrong one and were sure of it, write that down under "misunderstood": it matters more than being stuck.

| Task | Done when the tester says | Not done | Checks | In the data |
|---|---|---|---|---|
| 1 | Uncle Louis (4.2, against 3.4 for Tian Tian). And, in any words, that some reviews are left out, such as blank or very short ones, or ones given in exchange for something. "It uses only the newest reviews" is also right | Tian Tian, "it is the Google score", or no idea why it differs | Finding a place, Reviews+ | Both ratings |
| 2 | Any one of Izakaya Unatoto, Group Therapy Coffee, Gong He Guan or The Wired Monkey | Any other place. The app does not know the aircon or the price of some, so those are not done either | Filters, typical spend | "Yes" or "Partial" for aircon, and a band up to "$20–30" |
| 3 | Yes. It costs $19.78, and service charge and GST are already in that price | "No, because of ++", or $19.78 with charges still to add. Also the wrong dish: Salmon & Ikura Don is $28.18 | Nett prices | Salmon Don is $19.78, "Charges added" |
| 4 | About $6.35, and that it is an estimate: the menu does not say whether charges are extra, so it could be less | $6.35 as a definite price, or "$6.35 plus charges". Iced is $7.55 | "est." | Black Coffee (Hot) is $6.35 and estimated |
| 5 | 17 minutes: train from Bugis to Maxwell, then a 1 minute walk | 14 minutes, which is from Raffles Place, where the app starts. Or 1 minute, which is only the walk | Starting point, travel time | 17 min, if the train table is unchanged |
| 6 | Any one of Lao Ban Soya Beancurd, Uncle Louis, Rojak · Popiah & Cockle, Ah Zhong Roasted Delights or Petite Krumbs. And that Tian Tian might take them, so ask or look for a sticker | "Tian Tian does not take them" | Filters, "Not found on official list" | The five are "On official list". Tian Tian is not |
| 7 | No, because the app does not know | "It has no aircon", or "yes" | "Unknown" | Shukuu's aircon is "Unknown" |

For tasks 1, 3, 4, 5 and 6, both parts are needed. If only one is right, write "part".

**Task 2:** only Izakaya Unatoto is a plain "Yes". The other three are "Partial", with some seats without aircon. Note whether the tester saw that, but count any of the four as done.

## Tried on the live site

29 December 2026, by an agent, at 375 px wide in the Chrome and Safari engines, with Playwright. This was the design before ticket 27.

| Task | Chrome engine | Safari engine | Noticed |
|---|---|---|---|
| 1 | Can be done | Can be done | Searching "chicken rice" finds 4 places |
| 2 | Can be done | Can be done | The list does not say which places are only "Partial" |
| 3 | Can be done | Can be done | The dish is a long way down the page |
| 4 | Can be done | Can be done | |
| 5 | Can be done | Can be done | A search or filter left on from an earlier task can hide the place |
| 6 | Can be done | Can be done | With the voucher filter still on, a search for Tian Tian finds 0 places |
| 7 | Can be done | Can be done | |

All 7 were also done one after another in the same tab, clearing a search or filter only when it was in the way. An agent already knows where things are, so this shows that the tasks can be done, not that they are easy or take 10 minutes.
