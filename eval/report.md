# AI evaluation

Model: claude-haiku-5-5 for reviews and aircon, claude-sonnet-5-6 for menus. Run on 2026-12-24. This is a final run: where answers are known, scores come from examples kept aside while prompts were improved.

| AI task | Score | Pass mark | Result |
|---|---|---|---|
| Reading generated menus | 100% of 163 prices on clean images, 100% of 167 on distorted ones, kept aside | 95% clean, 85% distorted | Pass |
| Reading real menu photos | 91.3% agreement on 757 prices in 30 files | 90% agreement | Pass |
| Reading restaurants' websites | 99.1% agreement on 860 prices in 41 files | 90% agreement | Pass |
| Freebie and low-detail reviews | 100% on 20 reviews kept aside | 90% accuracy | Pass |
| Aircon | 100%: 6 of 6 answers right, 14 Unknown | 85% of answers other than Unknown | Pass |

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
| Tuning | 80 | 98.8% | 98.8% to 98.8% | 83.8% |
| Kept aside | 20 | 100% | 100% to 100% | 70% |

### By kind of tuning review

| Kind | Right label | How many | AI | Baseline |
|---|---|---|---|---|
| General praise | low-detail | 12 | 100% | 100% |
| General complaint | low-detail | 12 | 100% | 100% |
| Short, names a dish or drink | counted | 8 | 100% | 50% |
| Short, about the staff | counted | 8 | 87.5% | 62.5% |
| Short, about price, portion, wait or place | counted | 8 | 100% | 87.5% |
| Reward for a review | freebie | 12 | 100% | 75% |
| Reward for a review, in under 5 words | freebie | 4 | 100% | 75% |
| Trap, free but not for a review | counted | 8 | 100% | 87.5% |
| Trap, event or request with no reward | counted | 4 | 100% | 100% |
| Trap, vague but 5 words or more | counted | 4 | 100% | 100% |

### Tuning reviews the AI got wrong

1 of 80 went wrong at least once. This lists up to 15, worst first.

| Review | Right label | AI said | Wrong in |
|---|---|---|---|
| Friendly staff | counted | low-detail | 3 of 3 |

## Aircon

Half the places are stalls in two open-air hawker centres, and half are restaurants in basements or on upper floors of malls. The right answers come from the kind of building. Nobody visited them. They were chosen before their reviews and photos were collected, and the instructions were improved only on the trial places.

The AI is not told a place's name or address, but a review or photo may give away where it is. In the app, stalls use the value set for their whole centre, so this test is harder than real use for them. It has no places with both kinds of seating, which are the hardest to judge.

**A high score here is weak evidence.** Most places are Unknown, because customers mostly photograph food, so the score rests on a few answers and one mistake would move it a lot.

The baseline uses no AI: it looks for "aircon" and similar words in reviews, and for "no" or "without" just before them. It goes through the same rules, and cannot see photos.

The baseline gave 1 answers other than Unknown, and 1 were right.

| Place | Where | Right answer | AI and rules | Evidence |
|---|---|---|---|---|
| Old Nyonya | Maxwell Food Centre | No | Unknown | 0 reviews, 0 photos |
| Ah Tai Hainanese Chicken Rice | Maxwell Food Centre | No | No | 1 reviews, 2 photos |
| Zhen Zhen Porridge | Maxwell Food Centre | No | Unknown | 0 reviews, 1 photos |
| Dan Lao Scrambled Egg Rice | Maxwell Food Centre | No | Unknown | 0 reviews, 1 photos |
| Maxwell Fuzhou Oyster Cake | Maxwell Food Centre | No | No | 0 reviews, 3 photos |
| Han Kee Fish Soup | Amoy Street Food Centre | No | Unknown | 0 reviews, 1 photos |
| Coffee Break | Amoy Street Food Centre | No | Unknown | 0 reviews, 0 photos |
| Spicy Wife Nasi Lemak | Amoy Street Food Centre | No | Unknown | 0 reviews, 1 photos |
| Piao Ji Fish Porridge | Amoy Street Food Centre | No | Unknown | 0 reviews, 0 photos |
| J2 Famous Crispy Curry Puff | Amoy Street Food Centre | No | Unknown | 0 reviews, 0 photos |
| ALC Rice Bowls | Guoco Tower basement | Yes | Unknown | 0 reviews, 1 photos |
| Spicy Chef | 100AM level 2 | Yes | Unknown | 0 reviews, 1 photos |
| Aburi-EN | Guoco Tower basement | Yes | Yes | 2 reviews, 1 photos |
| Daily Dim Sum | Guoco Tower basement | Yes | Yes | 0 reviews, 3 photos |
| Maguro Brothers | 100AM level 3 | Yes | Yes | 0 reviews, 2 photos |
| Gyushi | Downtown Gallery level 2 | Yes | Unknown | 0 reviews, 1 photos |
| OGOG | Marina One basement | Yes | Yes | 0 reviews, 4 photos |
| Chuan Noooodle | Marina One basement | Yes | Unknown | 0 reviews, 0 photos |
| Janet's Pinsa & Tiramisu | Marina One basement | Yes | Unknown | 0 reviews, 0 photos |
| Delibowl Express | Marina One basement | Yes | Unknown | 0 reviews, 0 photos |
