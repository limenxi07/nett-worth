# AI evaluation

Model: claude-haiku-5-5 for reviews, aircon and date night, claude-sonnet-5-6 for menus. Run on 2026-12-24. This is a final run: where answers are known, scores come from examples kept aside while prompts were improved.

| AI task | Score | Pass mark | Result |
|---|---|---|---|
| Reading generated menus | 100% of 163 prices on clean images, 100% of 167 on distorted ones, kept aside | 95% clean, 85% distorted | Pass |
| Reading real menu photos | 91.3% agreement on 757 prices in 30 files | 90% agreement | Pass |
| Reading restaurants' websites | 99.1% agreement on 860 prices in 41 files | 90% agreement | Pass |
| Freebie and low-detail reviews | 100% on 20 reviews kept aside | 90% accuracy | Pass |
| Dish opinions, SemEval-2014 | 93.7% on 269 dishes found, kept aside | 80% accuracy, and 10 points above the baseline | Pass |
| Dish opinions, DimABSA | 93.2% on 440 dishes found, kept aside | 80% accuracy, and 10 points above the baseline | Pass |
| Dish opinions, trial places | 77.3% agreement on 1346 dish mentions | None | No pass mark |
| Aircon | 92.3%: 12 of 13 answers right, 7 Unknown | 85% of answers other than Unknown | Pass |
| Date night | 92.3%: 12 of 13 assessed places right, 7 not assessed | 80% of assessed places | Pass |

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

claude-sonnet-5-6 read 742 prices and claude-opus-5-6 read 707. Of the dishes both models named alike, 99.8% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Tian Tian Hainanese Chicken Rice | 27 | 92.6% |
| Lao Ban Soya Beancurd | 14 | 100% |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 130 | 99.2% |
| Rojak · Popiah & Cockle (#01-56) | 31 | 93.5% |
| Ah Zhong Roasted Delights | 253 | 84.2% |
| Petite Krumbs | 33 | 90.9% |
| Lin Da Ma @ Amoy Street Food Centre | 11 | 100% |
| James’ Quesadillas & Brunch | 158 | 92.4% |
| Izakaya Unatoto Guoco Tower | 6 | 100% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 2 | 100% |
| Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 32 | 100% |
| The Wired Monkey SG (The Hole) | 33 | 97% |
| Gong He Guan | 27 | 81.5% |

### Prices the models read differently

66 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-sonnet-5-6 | claude-opus-5-6 |
|---|---|---|---|
| Tian Tian Hainanese Chicken Rice | 39c77c3460b7 | Condiments (Ginger) $0.30 | not read |
| Rojak · Popiah & Cockle (#01-56) | 9b396b8724b1 | Popiah (Large) $4.00 | not read |
| Ah Zhong Roasted Delights | f742c64a7fdf | 4 Combo Rice/Noodle (3) $18.00 | not read |
| Ah Zhong Roasted Delights | f742c64a7fdf | 4 Pcs Wanton + 2 Pcs Dumpling Soup (Small) $3.00 | not read |
| Ah Zhong Roasted Delights | f742c64a7fdf | Braised Mushroom Chicken Feet (3) $9.00 | not read |
| Gong He Guan | 4546f974a030 | Yang Zhi Gan Lu $6.80 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | 4 Combo Rice/Noodle (Small) $12.00 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | Soy Sauce Chicken Roasted Pork Noodle/Rice (3) $10.00 | not read |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Bacon Quesadilla (Ala Carte) $7.00 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Bacon Quesadilla (Healthy Choice) $11.50 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Pork Burrito (Healthy Choice) $11.00 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Beef Burrito (Garden Salad) $9.00 |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 667af4b89a8c | not read | Liver/Gizzard (Per Plate) $3.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | Roasted Duck Roasted Pork Noodle/Rice (3) $10.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Soy Sauce Chicken Roasted Pork Noodle/Rice (2) $8.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Soy Sauce Chicken Roasted Pork Noodle/Rice (5) $15.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Roasted Duck Char Siew Noodle/Rice (3) $10.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Soy Sauce Chicken Char Siew Noodle/Rice (2) $8.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Soy Sauce Chicken Char Siew Noodle/Rice (5) $15.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Roasted Duck (Whole) $50.00 |

## Reading restaurants' websites

Two AI models read the same files, each without seeing the other's answers. This is agreement, not a measure of how often they are right: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models.

Dishes are matched by name first. Any left over are then matched by price alone, because the models often word one dish differently. So two different dishes that happen to cost the same can count as agreement. A dish that only one model read counts as a disagreement, and so does one dish read at two prices.

This rule was changed on 24 December 2026, after the scores had been seen. Before that, dishes were matched by name only, and both tests of real menus failed.

These are all the menu pages, PDFs and pictures found on the websites of the trial restaurants. There are only a few restaurants, so one unusual menu moves the score a lot.

claude-sonnet-5-6 read 859 prices and claude-opus-5-6 read 853. Of the dishes both models named alike, 100% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 166 | 99.4% |
| Izakaya Unatoto Guoco Tower | 214 | 100% |
| Bar-Roque Grill | 111 | 99.1% |
| Shukuu Japanese Izakaya and Bar | 151 | 97.4% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 218 | 99.1% |

### Prices the models read differently

8 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-sonnet-5-6 | claude-opus-5-6 |
|---|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | not read | Pizza Upgrade to 11 Inches (6 Slices) $10.00 |
| Bar-Roque Grill | 84fe4fa25bc5 | Premium Sorbet (per scoop) $6.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Sprite $4.50 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Ginger Ale $4.50 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Soda $4.50 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Shiitake Skewer $4.50 | not read |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | dc56bf012a0c | Chef's Menu, per person (Small) $78.00 | not read |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | dc56bf012a0c | Chef's Menu, per person (Large) $130.00 | not read |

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
| Tuning | 400 | 696 | 69.3% | 92.9% | 59.1% | 73.9% | 64.4% | 35 |
| Kept aside | 192 | 346 | 77.7% | 93.7% | 65.4% | 74.3% | 72.8% | 28 |

### By right answer, tuning dishes

| Right answer | How many | Found by the AI | AI | Baseline |
|---|---|---|---|---|
| positive | 467 | 76.2% | 96.1% | 61.2% |
| neutral | 104 | 52.9% | 76.4% | 78.2% |
| negative | 125 | 56.8% | 90.1% | 33.8% |

### Tuning dishes the AI got wrong or missed

248 of 696. This lists up to 15.

| Sentence number | Right answer | AI said |
|---|---|---|
| 1514 | neutral | not found |
| 1344 | positive | not found |
| 1139 | positive | neutral |
| 1119 | neutral | not found |
| 1119 | neutral | not found |
| 3003 | positive | not found |
| 3003 | positive | not found |
| 3003 | positive | not found |
| 3003 | positive | not found |
| 911 | negative | neutral |
| 911 | negative | not found |
| 3004 | neutral | not found |
| 3693 | positive | not found |
| 3693 | positive | not found |
| 3095 | neutral | negative |

## Dish opinions, DimABSA

The sentences come from the English restaurant part of DimABSA, made for SemEval-2026 from Yelp reviews and labelled by people. It was added because SemEval-2014 is old. Its answers were published in February 2026, so the AI is less likely to have seen them in training, but it may have seen the reviews. They are single sentences, and none are known to be about Singapore.

The score is how often the AI gave the same opinion as the people did, on the dishes it found. Dishes it missed are not counted, but the table shows how many it found. **This rule was changed after scores on tuning sentences were seen, and before the sentences kept aside were read.** At first a missed dish counted as wrong. Most of what the AI missed was not a dish: people had marked ingredients such as garlic or crust, which this app should not list. The table still shows the score under the first rule.

General words such as "food" or "menu" are not used, and nor are dishes with two different opinions, because they have no one right answer.

The baseline uses no AI. It judges the same dishes, by counting praising and complaining words in the sentence. "Always positive" shows what guessing would score. If that is higher than the baseline, it is the fairer number to compare with.

The dataset marks which words are about food or drink, so no rule is needed to choose them. Its authors forbid commercial use and give no licence for sharing it. So sentences are given here by their number only.

| Sentences | How many | Dishes | Found by the AI | AI | Baseline | Always positive | AI, if missed is wrong | Names the AI gave that were not scored |
|---|---|---|---|---|---|---|---|---|
| Tuning | 83 | 121 | 83.5% | 93.1% | 85.1% | 86.1% | 77.7% | 18 |
| Kept aside | 385 | 564 | 78% | 93.2% | 76.4% | 79.3% | 72.7% | 53 |

### By right answer, tuning dishes

| Right answer | How many | Found by the AI | AI | Baseline |
|---|---|---|---|---|
| positive | 102 | 85.3% | 95.4% | 92% |
| neutral | 9 | 66.7% | 50% | 33.3% |
| negative | 10 | 80% | 100% | 50% |

### Tuning dishes the AI got wrong or missed

27 of 121. This lists up to 15.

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
| rest26_asqp_dev_45 | positive | not found |
| rest26_asqp_dev_58 | positive | not found |
| rest26_asqp_dev_67 | positive | not found |
| rest26_asqp_dev_67 | positive | not found |
| rest26_asqp_dev_68 | positive | not found |
| rest26_asqp_dev_89 | neutral | negative |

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

**Date night is a matter of taste, and this test compares clear extremes.** Half the places are restaurants that at least two published lists call romantic, and half are fast-food outlets and food courts. A good score shows that the AI can tell these apart. It does not show that it is right about the many ordinary restaurants in between, or that you would agree with it.

The lists, and how the places were picked from them, are in `eval/date_night/places.yaml`. They were chosen before their reviews and photos were collected, and the instructions were written using only the trial places. One restaurant on two lists, NOX, was left out because guests eat in the dark. Nobody visited any of them. The AI is not told a place's name, but a logo or a famous view in a photo may give it away.

**The rule changed after a score was seen.** At first only photos counted. That scored 80%, with 4 of 5 assessed places right and 15 not assessed, and the word search used as a baseline did better. So the owner chose to let reviews give the tag too. The words are the baseline's own, already known to do well on these 20 places, so this is no longer an independent test. The trial places' reviews showed that 2 reviews should be needed and that "not romantic" should not count, but it was also known by then that one review had wrongly tagged a fast-food outlet here.

A place gets the tag if its photos pass or 2 reviews suggest a date night. Without either, it needs 3 photos that show the place itself, or it is "not assessed" and left out of the score. In the app, food courts are never assessed. Here they are, to test the rule itself. **Look at how many were assessed before trusting the score:** with only a few, one mistake moves it a lot, and it says little about the rest. Fast food is also easier to get right, because a place without a tag is the usual answer.

The baseline uses no AI and no photos. It gives a place the tag if even one of its reviews has "romantic", "date night", "anniversary" or "candlelit", even in "not romantic".

Photos were read by claude-haiku-5-5.

The tag went to 9 of 10 romantic places and 0 of 10 ordinary ones.

| Method | Score |
|---|---|
| Photos and reviews, as in the app | 92.3%: 12 of 13 right, 7 not assessed |
| Photos alone | 80%: 4 of 5 right, 15 not assessed |
| Baseline, words in reviews | 95%: 19 of 20 right, 0 not assessed |

Wrong: SUSHISAMBA.

| Place | Kind | Right answer | Photos and reviews | Photos alone | Baseline | Photos used | Reviews that suggest it |
|---|---|---|---|---|---|---|---|
| Arbora | Romantic: Eatbook, Chope | Date night | Date night | Not assessed | Date night | 2 of 15 | 4 |
| SKAI | Romantic: Eatbook, Honeycombers | Date night | Date night | Not assessed | Date night | 1 of 15 | 3 |
| The Summerhouse | Romantic: Eatbook, Honeycombers | Date night | Date night | Not assessed | Date night | 1 of 15 | 3 |
| Altro Zafferano | Romantic: Eatbook, Honeycombers | Date night | Date night | Not assessed | Date night | 2 of 15 | 2 |
| Mott 32 | Romantic: Chope, Honeycombers | Date night | Date night | Not assessed | Date night | 2 of 15 | 2 |
| Firangi Superstar | Romantic: Tatler, SilverKris | Date night | Date night | Not assessed | Date night | 1 of 15 | 3 |
| The Cliff | Romantic: Chope, Honeycombers | Date night | Date night | Not assessed | Date night | 0 of 15 | 3 |
| SUSHISAMBA | Romantic: Chope, Tatler | Date night | No tag | No tag | Date night | 3 of 15 | 1 |
| Claudine | Romantic: Chope, Honeycombers, Tatler | Date night | Date night | Not assessed | Date night | 1 of 15 | 5 |
| JAAN by Kirk Westaway | Romantic: Honeycombers, Tatler | Date night | Date night | Date night | Date night | 6 of 15 | 4 |
| McDonald's, Gardens by the Bay | Fast food | No tag | Not assessed | Not assessed | No tag | 2 of 15 | 0 |
| Jollibee, Suntec City | Fast food | No tag | Not assessed | Not assessed | No tag | 0 of 15 | 0 |
| Chick-fil-A, Bugis+ | Fast food | No tag | Not assessed | Not assessed | Date night | 0 of 15 | 1 |
| KFC, Tiong Bahru Plaza | Fast food | No tag | Not assessed | Not assessed | No tag | 1 of 6 | 0 |
| GOPIZZA, Suntec City | Fast food | No tag | No tag | No tag | No tag | 4 of 15 | 0 |
| Food Republic, Suntec City | Food court | No tag | Not assessed | Not assessed | No tag | 0 of 15 | 0 |
| The Food Place, Raffles City | Food court | No tag | Not assessed | Not assessed | No tag | 2 of 15 | 0 |
| Jurassic Nest, Gardens by the Bay | Food court | No tag | No tag | No tag | No tag | 8 of 15 | 0 |
| Essen, The Pinnacle | Food court | No tag | Not assessed | Not assessed | No tag | 1 of 15 | 0 |
| Koufu, SMU | Food court | No tag | No tag | No tag | No tag | 4 of 11 | 0 |
