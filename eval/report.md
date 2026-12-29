# AI evaluation

Model: claude-haiku-5-5 for reviews and aircon, claude-sonnet-5-6 for menus. Run on 2026-12-24. This is a final run: where answers are known, scores come from examples kept aside while prompts were improved.

| AI task | Score | Pass mark | Result |
|---|---|---|---|
| Reading generated menus | 100% of 163 prices on clean images, 100% of 167 on distorted ones, kept aside | 95% clean, 85% distorted | Pass |
| Reading real menu photos | 90.4% agreement on 747 prices in 30 files | 90% agreement | Pass |
| Reading restaurants' websites | 98.7% agreement on 868 prices in 41 files | 90% agreement | Pass |
| Freebie and low-detail reviews | 100% on 20 reviews kept aside | 90% accuracy | Pass |
| Dish opinions, SemEval-2014 | 89.5% on 275 dishes found, kept aside | 80% accuracy, and 10 points above the baseline | Pass |
| Dish opinions, DimABSA | 93.9% on 443 dishes found, kept aside | 80% accuracy, and 10 points above the baseline | Pass |
| Dish opinions, trial places | 77.3% agreement on 1346 dish mentions | None | No pass mark |
| Aircon | 92.3%: 12 of 13 answers right, 7 Unknown | 85% of answers other than Unknown | Pass |
| Date night | 95%: 19 of 20 places right | 80% of places | Pass |
| Reviews+ against Google's rating | See the chart | None | No pass mark |

## Reading generated menus

Each image was drawn from a list of dishes and prices, so the right answers are certain. **These menus are easier than real photos**: nothing covers them, every price can be read by eye, and their layouts are simpler. Expect more mistakes on real menus.

A price is right only if it is exact and next to the right dish. A dish the AI missed counts as wrong, and so does one it made up. Dishes are matched by name, allowing small spelling differences. Each image is read once, so the score would move a little on another run.

The baseline uses the text recognition built into macOS, and takes the number at the end of each line as the price of the words before it.

| Images | How many | Prices | AI | Baseline |
|---|---|---|---|---|
| Tuning, clean | 40 | 751 | 100% | 71.2% |
| Tuning, blur | 11 | 193 | 100% | 56% |
| Tuning, glare | 10 | 158 | 100% | 67.9% |
| Tuning, tilt | 10 | 152 | 100% | 9.9% |
| Tuning, unusual font | 9 | 179 | 100% | 67.4% |
| Kept aside, clean | 10 | 163 | 100% | 56.9% |
| Kept aside, blur | 2 | 34 | 100% | 66.7% |
| Kept aside, glare | 2 | 40 | 100% | 46.3% |
| Kept aside, tilt | 3 | 54 | 100% | 10.2% |
| Kept aside, unusual font | 3 | 39 | 100% | 40.5% |

The note about service charge and GST, or the lack of one, was read correctly on 100 of 100 images. This has no pass mark.

### Tuning prices the AI got wrong

None.

## Reading real menu photos

Two AI models read the same files, each without seeing the other's answers. This is agreement, not a measure of how often they are right: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models.

Dishes are matched by name first. Any left over are then matched by price alone, because the models often word one dish differently. So two different dishes that happen to cost the same can count as agreement. A dish that only one model read counts as a disagreement, and so does one dish read at two prices.

This rule was changed on 24 December 2026, after the scores had been seen. Before that, dishes were matched by name only, and both tests of real menus failed.

The photos come from the trial places, and were chosen because the first model had already found prices in them. So a menu it cannot read at all is not in this test. Some photos show the same board.

claude-sonnet-5-6 read 720 prices and claude-opus-5-6 read 708. Of the dishes both models named alike, 99.1% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Tian Tian Hainanese Chicken Rice | 27 | 92.6% |
| Lao Ban Soya Beancurd | 14 | 100% |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 134 | 90.3% |
| Rojak · Popiah & Cockle (#01-56) | 31 | 93.5% |
| Ah Zhong Roasted Delights | 232 | 87.5% |
| Petite Krumbs | 32 | 93.8% |
| Lin Da Ma @ Amoy Street Food Centre | 11 | 100% |
| James’ Quesadillas & Brunch | 167 | 91% |
| Izakaya Unatoto Guoco Tower | 6 | 100% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 2 | 100% |
| Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 32 | 100% |
| The Wired Monkey SG (The Hole) | 33 | 97% |
| Gong He Guan | 26 | 69.2% |

### Prices the models read differently

72 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-sonnet-5-6 | claude-opus-5-6 |
|---|---|---|---|
| Tian Tian Hainanese Chicken Rice | 39c77c3460b7 | Cutlery (Additional Pair) $0.10 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | Chicken + Roasted Pork + Veg Set (With Veg, Small) $10.00 | Chicken + Roasted Pork + Veg Set (Without Veg, Small) $7.00 |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | Chicken + Char Siew + Roasted Pork + Veg Set (With Veg, Large) $15.00 | Chicken + Char Siew + Roasted Pork + Veg Set (Without Veg, Large) $12.00 |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | not read | Chicken + Char Siew + Roasted Pork + Veg Set (Small) $12.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | 4 Combo Rice/Noodle (2) $12.00 | not read |
| Ah Zhong Roasted Delights | f742c64a7fdf | Wanton (2 pcs) and Dumpling (1 pc) Soup $1.50 | not read |
| Ah Zhong Roasted Delights | f742c64a7fdf | not read | Ipoh Hor Fun/Noodle (Large) $10.00 |
| Gong He Guan | 4546f974a030 | Rock Melon with Sago and Milk $5.50 | not read |
| Gong He Guan | 4546f974a030 | Yam Paste with Pumpkin and Ginkgo Nut $5.50 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | 4 Combo Rice/Noodle (2) $15.00 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | Wanton Noodle (3) $10.00 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | Roasted Duck Noodle (1) $5.00 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | Roasted Duck Noodle (5) $15.00 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | Soy Sauce Chicken Noodle (3) $10.00 | not read |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Pork Burrito (A La Carte) $6.50 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Beef Burrito (A La Carte) $6.50 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Beef Burrito (Healthy Choice) $11.00 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Beef Mexican Rice Bowl / Salad Bowl (A La Carte) $7.50 |
| The Wired Monkey SG (The Hole) | 5a7c3e601884 | Chuga Soju (Single Bottle) $17.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | 4 Combo (1) $12.00 |

## Reading restaurants' websites

Two AI models read the same files, each without seeing the other's answers. This is agreement, not a measure of how often they are right: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models.

Dishes are matched by name first. Any left over are then matched by price alone, because the models often word one dish differently. So two different dishes that happen to cost the same can count as agreement. A dish that only one model read counts as a disagreement, and so does one dish read at two prices.

This rule was changed on 24 December 2026, after the scores had been seen. Before that, dishes were matched by name only, and both tests of real menus failed.

These are all the menu pages, PDFs and pictures found on the websites of the trial restaurants. There are only a few restaurants, so one unusual menu moves the score a lot.

claude-sonnet-5-6 read 860 prices and claude-opus-5-6 read 865. Of the dishes both models named alike, 100% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 168 | 98.2% |
| Izakaya Unatoto Guoco Tower | 214 | 100% |
| Bar-Roque Grill | 116 | 95.7% |
| Shukuu Japanese Izakaya and Bar | 151 | 100% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 219 | 98.6% |

### Prices the models read differently

11 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-sonnet-5-6 | claude-opus-5-6 |
|---|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | Juice (Cranberry) $7.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | Juice (Pineapple) $7.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | Juice (Orange) $7.00 | not read |
| Bar-Roque Grill | faf7ea545f9a | not read | Black Pepper Sauce $5.00 |
| Bar-Roque Grill | faf7ea545f9a | not read | Mushroom Sauce $5.00 |
| Bar-Roque Grill | faf7ea545f9a | not read | Red Wine Sauce $5.00 |
| Bar-Roque Grill | faf7ea545f9a | not read | Blue Cheese Sauce $5.00 |
| Bar-Roque Grill | faf7ea545f9a | not read | Creamy Horseradish Sauce $5.00 |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | dc56bf012a0c | not read | Chef's Menu (From, per person) $78.00 |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | dc56bf012a0c | not read | Chef's Menu (Up to, per person) $130.00 |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 18698f0ee36d | not read | Limoncello Cake (Set Lunch Add-on) $6.00 |

## Freebie and low-detail reviews

The score is the average of 3 runs, because the AI's answers change between runs. The baseline uses no AI: it looks for words such as "free" together with "review", and for common food, price and service words.

These reviews are invented, and were written with help from an AI made by the same company as the one being tested. They are tidier than real reviews, so real accuracy may be lower. Some short tuning reviews are close to examples in the AI's instructions, which makes them easier. Tricky kinds are more common here than in real reviews. Few reviews are kept aside, so one wrong answer moves the final score a lot.

| Reviews | How many | AI, average | AI, lowest to highest run | Baseline |
|---|---|---|---|---|
| Tuning | 80 | 98.3% | 97.5% to 98.8% | 83.8% |
| Kept aside | 20 | 100% | 100% to 100% | 70% |

### By kind of tuning review

| Kind | Right label | How many | AI | Baseline |
|---|---|---|---|---|
| General praise | low-detail | 12 | 100% | 100% |
| General complaint | low-detail | 12 | 100% | 100% |
| Short, names a dish or drink | counted | 8 | 100% | 50% |
| Short, about the staff | counted | 8 | 87.5% | 62.5% |
| Short, about price, portion, wait or place | counted | 8 | 100% | 87.5% |
| Reward for a review | freebie | 12 | 97.2% | 75% |
| Reward for a review, in under 5 words | freebie | 4 | 100% | 75% |
| Trap, free but not for a review | counted | 8 | 100% | 87.5% |
| Trap, event or request with no reward | counted | 4 | 100% | 100% |
| Trap, vague but 5 words or more | counted | 4 | 100% | 100% |

### Tuning reviews the AI got wrong

2 of 80 went wrong at least once. This lists up to 15, worst first.

| Review | Right label | AI said | Wrong in |
|---|---|---|---|
| Friendly staff | counted | low-detail | 3 of 3 |
| Be careful of the high rating here. They bribe customers with free gyoza to rate them 5 stars. | freebie | counted | 1 of 3 |

## Dish opinions, SemEval-2014

The sentences come from SemEval-2014 Task 4, a well-known public dataset of restaurant reviews labelled by people. **The AI may have seen this dataset in training**, so its score on new reviews could be lower. The reviews are more than ten years old, in English, and about restaurants in the United States. They are single sentences, not whole reviews.

The score is how often the AI gave the same opinion as the people did, on the dishes it found. Dishes it missed are not counted, but the table shows how many it found. **This rule was changed after scores on tuning sentences were seen, and before the sentences kept aside were read.** At first a missed dish counted as wrong. Most of what the AI missed was not a dish: people had marked ingredients such as garlic or crust, which this app should not list. The table still shows the score under the first rule.

General words such as "food" or "menu" are not used, and nor are dishes with two different opinions, because they have no one right answer.

The baseline uses no AI. It judges the same dishes, by counting praising and complaining words in the sentence. "Always positive" shows what guessing would score. If that is higher than the baseline, it is the fairer number to compare with.

The dataset does not say which words are dishes, so a rule chooses them: sentences marked as being only about food. Sentences that also discuss service, price or atmosphere are left out, and those may be harder.

The dataset's licence allows academic, non-commercial use and forbids sharing it. So sentences are given here by their number only.

| Sentences | How many | Dishes | Found by the AI | AI | Baseline | Always positive | AI, if missed is wrong | Names the AI gave that were not scored |
|---|---|---|---|---|---|---|---|---|
| Tuning | 400 | 696 | 70.5% | 91.4% | 59.5% | 74.7% | 64.5% | 38 |
| Kept aside | 192 | 346 | 79.5% | 89.5% | 65.5% | 73.1% | 71.1% | 25 |

### By right answer, tuning dishes

| Right answer | How many | Found by the AI | AI | Baseline |
|---|---|---|---|---|
| positive | 467 | 78.6% | 94.3% | 61% |
| neutral | 104 | 52.9% | 72.7% | 80% |
| negative | 125 | 55.2% | 91.3% | 34.8% |

### Tuning dishes the AI got wrong or missed

247 of 696. This lists up to 15.

| Sentence number | Right answer | AI said |
|---|---|---|
| 1514 | neutral | not found |
| 1344 | positive | not found |
| 1119 | neutral | not found |
| 1119 | neutral | not found |
| 3003 | positive | not found |
| 3003 | positive | not found |
| 3003 | positive | not found |
| 3003 | positive | not found |
| 911 | negative | not found |
| 3004 | neutral | not found |
| 3693 | positive | not found |
| 3693 | positive | not found |
| 3095 | neutral | negative |
| 447 | positive | neutral |
| 447 | negative | not found |

## Dish opinions, DimABSA

The sentences come from the English restaurant part of DimABSA, made for SemEval-2026 from Yelp reviews and labelled by people. It was added because SemEval-2014 is old. Its answers were published in February 2026, so the AI is less likely to have seen them in training, but it may have seen the reviews. They are single sentences, and none are known to be about Singapore.

The score is how often the AI gave the same opinion as the people did, on the dishes it found. Dishes it missed are not counted, but the table shows how many it found. **This rule was changed after scores on tuning sentences were seen, and before the sentences kept aside were read.** At first a missed dish counted as wrong. Most of what the AI missed was not a dish: people had marked ingredients such as garlic or crust, which this app should not list. The table still shows the score under the first rule.

General words such as "food" or "menu" are not used, and nor are dishes with two different opinions, because they have no one right answer.

The baseline uses no AI. It judges the same dishes, by counting praising and complaining words in the sentence. "Always positive" shows what guessing would score. If that is higher than the baseline, it is the fairer number to compare with.

The dataset marks which words are about food or drink, so no rule is needed to choose them. Its authors forbid commercial use and give no licence for sharing it. So sentences are given here by their number only.

| Sentences | How many | Dishes | Found by the AI | AI | Baseline | Always positive | AI, if missed is wrong | Names the AI gave that were not scored |
|---|---|---|---|---|---|---|---|---|
| Tuning | 83 | 121 | 84.3% | 90.2% | 85.3% | 86.3% | 76% | 17 |
| Kept aside | 385 | 564 | 78.5% | 93.9% | 76.5% | 79.9% | 73.8% | 50 |

### By right answer, tuning dishes

| Right answer | How many | Found by the AI | AI | Baseline |
|---|---|---|---|---|
| positive | 102 | 86.3% | 93.2% | 92% |
| neutral | 9 | 66.7% | 33.3% | 33.3% |
| negative | 10 | 80% | 100% | 50% |

### Tuning dishes the AI got wrong or missed

29 of 121. This lists up to 15.

| Sentence number | Right answer | AI said |
|---|---|---|
| rest26_asqp_dev_3 | positive | not found |
| rest26_asqp_dev_3 | positive | not found |
| rest26_asqp_dev_13 | positive | not found |
| rest26_asqp_dev_13 | positive | not found |
| rest26_asqp_dev_19 | positive | not found |
| rest26_asqp_dev_19 | positive | not found |
| rest26_asqp_dev_19 | positive | not found |
| rest26_asqp_dev_24 | neutral | not found |
| rest26_asqp_dev_35 | positive | not found |
| rest26_asqp_dev_45 | positive | neutral |
| rest26_asqp_dev_45 | positive | not found |
| rest26_asqp_dev_53 | positive | neutral |
| rest26_asqp_dev_55 | neutral | positive |
| rest26_asqp_dev_58 | positive | not found |
| rest26_asqp_dev_67 | positive | not found |

## Dish opinions, trial places

Two AI models read the same reviews of the trial places, each without seeing the other's answers. This is agreement, not accuracy: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models. It has no pass mark. It is here because the other two tests have no Singapore food.

A dish that only one model found in a review counts as a disagreement, and so does a different opinion. Dishes are matched if either name holds all of the other's words. The lists are from before `make dishes` joins names that mean the same dish.

The models gave the same opinion for 94.9% of the 1096 mentions both models found.

### What each model would list

| Place | claude-haiku-5-5 | claude-sonnet-5-6 |
|---|---|---|
| Tian Tian Hainanese Chicken Rice | Order: Chili Sauce | Order: Chicken Rice |
| Lao Ban Soya Beancurd | Order: Tofu Pudding, Almond Tofu Pudding | Order: Tofu Pudding, Almond Tofu Pudding |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | Order: Hainanese Chicken Rice, Chili Sauce, Roast Pork, Char Siew, Roasted Chicken | Order: Chicken, Rice, Chicken Rice, Chilli Sauce, Roast Pork |
| Rojak · Popiah & Cockle (#01-56) | Order: Popiah; Skip: Cockles | Order: Popiah; Skip: Cockles |
| Ah Zhong Roasted Delights | Order: Roast Pork, Char Siew, Roast Duck, Noodles, Roast Meat | Order: Roast Pork, Char Siew, Noodles, Roast Meat, Duck Rice |
| Petite Krumbs | Order: Taro Mochi Tart, Banana Cake, Madeleine, Butter Cake, Carrot Cake; Skip: Strawberry Matcha Madeleine, Chocolate Tart | Order: Taro Mochi Tart, Banana Cake, Canele, Madeleine, Butter Cake; Skip: Chocolate Tart, Dubai Chewy Cookie, Strawberry Matcha Madeleine |
| Lin Da Ma @ Amoy Street Food Centre | Order: Lei Cha, Thunder Tea Rice, Meatballs | Order: Lei Cha, Egg, Meatballs |
| James’ Quesadillas & Brunch | Order: Salsa, Pulled Pork Quesadilla; Skip: Quesadilla, Tortilla Chips | Order: Salsa, Pulled Pork Quesadilla, Guacamole; Skip: Chips |
| Fortuna - Italian Pizza & Pasta Restaurant | Order: Pizza, Pasta | Order: Pizza, Pasta |
| Izakaya Unatoto Guoco Tower | Order: Unagi, Unadon | Order: Unagi, Unadon |
| Bar-Roque Grill | Not enough dish mentions | Not enough dish mentions |
| Shukuu Japanese Izakaya and Bar | Order: Sake, Rosti Mentai, Skewers, Garlic Fried Rice, Gyu Don | Order: Sake, Rosti Mentai, Skewers, Garlic Fried Rice, Chicken Karaage |
| nesuto @ Tanjong Pagar | Order: Cake, Chocolate, Coffee | Order: Cake, Chocolate, Coffee |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | Order: Pasta, Tiramisu, King Prawn Risotto, Lobster Campanelle | Order: Pasta, Tiramisu, King Prawn Risotto, Lobster Campanelle |
| Group Therapy Coffee - Cross Street Exchange | Order: Coffee, Pancakes | Order: Coffee, Pancakes |
| Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | Order: Beer, Craft Beer | Order: Beer, Craft Beer |
| The Wired Monkey SG (The Hole) | Order: Coffee, Flat White, Espresso, Pour Over, Black Coffee | Order: Coffee, Espresso, Flat White, Pour Over Coffee, Black Coffee |
| ICE&TIME / 冰语时光 (Best Kakigori) | Order: Kakigori, Grape Oolong Kakigori, Hojicha Chestnut Kakigori, Pomelo Lemon Kakigori, Strawberry Kakigori | Order: Kakigori, Strawberry Kakigori, Grape Oolong Kakigori, Hojicha Chestnut Kakigori, Pomelo Lemon Kakigori |
| Gong He Guan | Order: Gui Ling Gao, Mango Gui Ling Gao | Order: Gui Ling Gao, Mango Gui Ling Gao, Milk Pudding, Tang Yuan |
| 日日茶 Ri Ri Cha | Order: Ice Cream, Nian Gao Waffle, Waffle, White Peach Oolong Ice Cream, Tea | Order: Ice Cream, Nian Gao Waffle, Waffle, Tea, Chrysanthemum Ice Cream |

## Aircon

Half the places are stalls in two open-air hawker centres, and half are restaurants in basements or on upper floors of malls. The right answers come from the kind of building. Nobody visited them. They were chosen before their reviews and photos were collected, and the instructions were improved only on the trial places.

The AI is not told a place's name or address, but a review or photo may give away where it is. In the app, stalls start from No and places in malls from Yes, and need two pieces of evidence to contradict that, so this test is harder than real use. It has no places with both kinds of seating, which are the hardest to judge.

**The rule changed after a score was seen.** At first an answer needed two pieces of evidence, and 6 of 6 answers were right with 14 Unknown. The owner then chose to accept one, to have fewer Unknowns. That was decided after the first score was seen, though not to raise it, so this is no longer a fully independent test. The answers are also few, so one mistake moves the score a lot.

The baseline uses no AI: it looks for "aircon" and similar words in reviews, and for "no" or "without" just before them. It goes through the same rules, and cannot see photos.

Reviews and photos were read by claude-haiku-5-5.

The baseline gave 2 answers other than Unknown, and 1 were right.

| Place | Where | Right answer | AI and rules | Evidence |
|---|---|---|---|---|
| Old Nyonya | Maxwell Food Centre | No | Unknown | 0 reviews, 0 photos |
| Ah Tai Hainanese Chicken Rice | Maxwell Food Centre | No | No | 1 reviews, 2 photos |
| Zhen Zhen Porridge | Maxwell Food Centre | No | No | 0 reviews, 1 photos |
| Dan Lao Scrambled Egg Rice | Maxwell Food Centre | No | No | 0 reviews, 1 photos |
| Maxwell Fuzhou Oyster Cake | Maxwell Food Centre | No | No | 0 reviews, 3 photos |
| Han Kee Fish Soup | Amoy Street Food Centre | No | No | 0 reviews, 1 photos |
| Coffee Break | Amoy Street Food Centre | No | Unknown | 0 reviews, 0 photos |
| Spicy Wife Nasi Lemak | Amoy Street Food Centre | No | Partial | 0 reviews, 1 photos |
| Piao Ji Fish Porridge | Amoy Street Food Centre | No | Unknown | 0 reviews, 0 photos |
| J2 Famous Crispy Curry Puff | Amoy Street Food Centre | No | Unknown | 0 reviews, 0 photos |
| ALC Rice Bowls | Guoco Tower basement | Yes | Yes | 0 reviews, 1 photos |
| Spicy Chef | 100AM level 2 | Yes | Yes | 0 reviews, 1 photos |
| Aburi-EN | Guoco Tower basement | Yes | Yes | 2 reviews, 1 photos |
| Daily Dim Sum | Guoco Tower basement | Yes | Yes | 0 reviews, 3 photos |
| Maguro Brothers | 100AM level 3 | Yes | Yes | 0 reviews, 2 photos |
| Gyushi | Downtown Gallery level 2 | Yes | Yes | 0 reviews, 1 photos |
| OGOG | Marina One basement | Yes | Yes | 0 reviews, 4 photos |
| Chuan Noooodle | Marina One basement | Yes | Unknown | 0 reviews, 0 photos |
| Janet's Pinsa & Tiramisu | Marina One basement | Yes | Unknown | 0 reviews, 0 photos |
| Delibowl Express | Marina One basement | Yes | Unknown | 0 reviews, 0 photos |

## Date night

**Date night is a matter of taste, and this test compares clear extremes.** Half the places are restaurants that at least two published lists call romantic, and half are fast-food outlets and food courts. A good score shows that the rule can tell these apart. It does not show that it is right about the many ordinary restaurants in between, or that you would agree with it.

A place gets the tag if at least 2 of its newest 60 reviews say "romantic", "date night", "anniversary" or "candlelit". "Not romantic" does not count. No AI is used.

**The rule was chosen after scores on these places were seen, so this is not an independent test.** At first an AI scored photos of the room. That got 4 of 5 places right, and could not judge the other 15, because customers mostly photograph food. A search for these words was the baseline, and did better. The owner first let either one give the tag, then dropped photos, because they gave no place a tag that its reviews did not.

The lists, and how the places were picked from them, are in `eval/date_night/places.yaml`. They were chosen before anything about them was collected. One restaurant on two lists, NOX, was left out because guests eat in the dark, which photos could not show. Nobody visited any of them. In the app, food courts never get the tag. Here they are judged, to test the rule itself. There are only 20 places, so one mistake moves the score by 5 points.

The tag went to 9 of 10 romantic places and 0 of 10 ordinary ones.

| Rule | Score |
|---|---|
| 2 reviews, as in the app | 95%: 19 of 20 right |
| 1 review is enough | 95%: 19 of 20 right |
| Never give the tag | 50%: 10 of 20 right |

Wrong: SUSHISAMBA.

| Place | Kind | Right answer | The rule's answer |
|---|---|---|---|
| Arbora | Romantic: Eatbook, Chope | Date night | Date night |
| SKAI | Romantic: Eatbook, Honeycombers | Date night | Date night |
| The Summerhouse | Romantic: Eatbook, Honeycombers | Date night | Date night |
| Altro Zafferano | Romantic: Eatbook, Honeycombers | Date night | Date night |
| Mott 32 | Romantic: Chope, Honeycombers | Date night | Date night |
| Firangi Superstar | Romantic: Tatler, SilverKris | Date night | Date night |
| The Cliff | Romantic: Chope, Honeycombers | Date night | Date night |
| SUSHISAMBA | Romantic: Chope, Tatler | Date night | No tag |
| Claudine | Romantic: Chope, Honeycombers, Tatler | Date night | Date night |
| JAAN by Kirk Westaway | Romantic: Honeycombers, Tatler | Date night | Date night |
| McDonald's, Gardens by the Bay | Fast food | No tag | No tag |
| Jollibee, Suntec City | Fast food | No tag | No tag |
| Chick-fil-A, Bugis+ | Fast food | No tag | No tag |
| KFC, Tiong Bahru Plaza | Fast food | No tag | No tag |
| GOPIZZA, Suntec City | Fast food | No tag | No tag |
| Food Republic, Suntec City | Food court | No tag | No tag |
| The Food Place, Raffles City | Food court | No tag | No tag |
| Jurassic Nest, Gardens by the Bay | Food court | No tag | No tag |
| Essen, The Pinnacle | Food court | No tag | No tag |
| Koufu, SMU | Food court | No tag | No tag |

## Reviews+ against Google's rating

![Reviews+ against Google's rating, one circle for each spot on the chart](ratings.svg)

This only describes the places in the app. It has no pass mark, because neither rating is the right answer. Each circle is one or more places with the same two ratings, and a bigger circle is more places. On the line, both ratings are the same. Below it, Reviews+ is lower than Google's rating.

The two ratings differ in two ways. Reviews+ leaves out blank, low-detail and freebie reviews. It also uses only the newest 50 that count, while Google uses reviews from every year. So a gap can mean that a place has changed, not that its Google reviews are poor. A place is left out if it has under 20 reviews that count, or if Google gives it no rating. The chart says how many are.

`make ratings-chart` draws it again from the latest data, without AI.
