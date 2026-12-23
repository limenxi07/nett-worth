# AI evaluation

Model: claude-haiku-5-5. Run on 2026-12-24. This is a final run: where answers are known, scores come from examples kept aside while prompts were improved.

| AI task | Score | Pass mark | Result |
|---|---|---|---|
| Reading generated menus | 100% of 163 prices on clean images, 100% of 167 on distorted ones, kept aside | 95% clean, 85% distorted | Pass |
| Reading real menu photos | 47.5% agreement on 790 prices in 30 files | 90% agreement | Fail |
| Reading restaurants' websites | 79.6% agreement on 953 prices in 41 files | 90% agreement | Fail |
| Freebie and low-detail reviews | 96.7% on 20 reviews kept aside | 90% accuracy | Pass |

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

A dish that only one model read counts as a disagreement. So does a dish the models named very differently, such as two translations of one Chinese name, even if the price is the same.

The photos come from the trial places, and were chosen because the first model had already found prices in them. So a menu it cannot read at all is not in this test. Some photos show the same board.

claude-haiku-5-5 read 436 prices and claude-sonnet-5-6 read 742. Of the dishes both models read, 96.6% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Tian Tian Hainanese Chicken Rice | 32 | 62.5% |
| Lao Ban Soya Beancurd | 14 | 100% |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 142 | 62.7% |
| Rojak · Popiah & Cockle (#01-56) | 35 | 48.6% |
| Ah Zhong Roasted Delights | 261 | 21.1% |
| Petite Krumbs | 32 | 81.2% |
| Lin Da Ma @ Amoy Street Food Centre | 11 | 100% |
| James’ Quesadillas & Brunch | 160 | 41.2% |
| Izakaya Unatoto Guoco Tower | 8 | 37.5% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 2 | 50% |
| Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 32 | 96.9% |
| The Wired Monkey SG (The Hole) | 33 | 97% |
| Gong He Guan | 28 | 35.7% |

### Prices the models read differently

415 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-haiku-5-5 | claude-sonnet-5-6 |
|---|---|---|---|
| Tian Tian Hainanese Chicken Rice | 39c77c3460b7 | Chilli $0.30 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | not read | Chicken + Roasted Pork Set without Veg (Small) $7.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | not read | 4 Combo Rice/Noodle (1) $12.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | not read | Soy Sauce Chicken Noodle (4) $12.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | not read | Braised Mushroom Chicken Feet & Dumpling (2) $10.00 |
| James’ Quesadillas & Brunch | 56c60ffbf321 | not read | Upsize Burrito (10" to 12") $1.50 |
| Gong He Guan | 4546f974a030 | 24 Herbs Original Herbal Tea with Cough or Sore Throat Powder $4.20 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 20c97e8589c0 | Liver/Gizzard (Per Plate) $0.80 | Liver/Gizzard (Per Plate) $3.00 |
| Ah Zhong Roasted Delights | 3e8f01b35794 | not read | Roasted Pork Char Siew Rice/Noodle (1) $5.00 |
| Ah Zhong Roasted Delights | 3e8f01b35794 | not read | Soy Sauce Chicken Char Siew Rice/Noodle (1) $5.00 |
| Ah Zhong Roasted Delights | 3e8f01b35794 | not read | Soy Sauce Chicken Char Siew Noodle/Rice (2) $8.00 |
| Petite Krumbs | 48308b861d29 | not read | Valrhona Chocolate Tart $3.20 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Mozzarella Cheese $1.00 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Eggplant Burrito (Healthy Choice) $11.00 |
| Izakaya Unatoto Guoco Tower | eb2a41e351e5 | not read | Tonkotsu Ramen Set $25.00 |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 667af4b89a8c | Char Siew + Roasted Pork + Veg Set (4 pax) $46.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | 3 Combo Rice/Noodle with Roasted Duck (2) $10.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Soy Sauce Chicken Roasted Pork Rice/Noodle (4) $12.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Soy Sauce Chicken Roasted Pork Noodle/Rice (5) $15.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Soy Sauce Chicken Noodle (1) $5.00 |

## Reading restaurants' websites

Two AI models read the same files, each without seeing the other's answers. This is agreement, not a measure of how often they are right: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models.

A dish that only one model read counts as a disagreement. So does a dish the models named very differently, such as two translations of one Chinese name, even if the price is the same.

These are all the menu pages, PDFs and pictures found on the websites of the trial restaurants. There are only a few restaurants, so one unusual menu moves the score a lot.

claude-haiku-5-5 read 853 prices and claude-sonnet-5-6 read 859. Of the dishes both models read, 100% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 179 | 82.1% |
| Izakaya Unatoto Guoco Tower | 230 | 86.1% |
| Bar-Roque Grill | 137 | 64.2% |
| Shukuu Japanese Izakaya and Bar | 187 | 62% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 220 | 95.5% |

### Prices the models read differently

194 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-haiku-5-5 | claude-sonnet-5-6 |
|---|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | Wood Fire Bread $18.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | Chianti Tuscany (Half Bottle) $68.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | not read | Chianti, Tuscany (Half Bottle 375ml) $68.00 |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | not read | Mocktails $12.00 |
| Izakaya Unatoto Guoco Tower | 9291517ac3d8 | Kawagoe (Glass) $12.80 | not read |
| Izakaya Unatoto Guoco Tower | 9291517ac3d8 | not read | Tomino Hozan [Sweet Potato] (Glass) $12.80 |
| Izakaya Unatoto Guoco Tower | 312dbf928230 | Teriyaki Salmon topped with Ikura Set (Single Item) $15.90 | not read |
| Bar-Roque Grill | 84fe4fa25bc5 | Snails Tarte Flambée $24.00 | not read |
| Bar-Roque Grill | 84fe4fa25bc5 | not read | Alsatian Tarte Flambée (Classic) $20.00 |
| Bar-Roque Grill | 84fe4fa25bc5 | not read | Wagyu Patty Burger (200g), Morbier Cheese, Baby Romaine, Fries $36.00 |
| Bar-Roque Grill | faf7ea545f9a | Bone Marrow Top Up $30.00 | not read |
| Bar-Roque Grill | faf7ea545f9a | not read | Beef Wellington Mushroom & Spinach, Red Wine Jus $55.00 |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Sake 360ml (Standard) $60.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Chita (45ml) $16.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Mugiichi (2) $118.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Sunagimo (Gizzard) $5.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | not read | Sake of the Week (180ml, Premium) $37.00 |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | not read | Ikkomon Sweet Potato Shochu (Bottle) $118.00 |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | not read | Gentei Kawabe Rice Shochu (Bottle) $118.00 |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | dc56bf012a0c | Caserecce Cacio e Pepe (2-3 pax) $68.00 | not read |

## Freebie and low-detail reviews

The score is the average of 3 runs, because the AI's answers change between runs. The baseline uses no AI: it looks for words such as "free" together with "review", and for common food, price and service words.

These reviews are invented, and were written with help from an AI made by the same company as the one being tested. They are tidier than real reviews, so real accuracy may be lower. Some short tuning reviews are close to examples in the AI's instructions, which makes them easier. Tricky kinds are more common here than in real reviews. Few reviews are kept aside, so one wrong answer moves the final score a lot.

| Reviews | How many | AI, average | AI, lowest to highest run | Baseline |
|---|---|---|---|---|
| Tuning | 80 | 98.3% | 97.5% to 98.8% | 83.8% |
| Kept aside | 20 | 96.7% | 90% to 100% | 70% |

### By kind of tuning review

| Kind | Right label | How many | AI | Baseline |
|---|---|---|---|---|
| General praise | low-detail | 12 | 100% | 100% |
| General complaint | low-detail | 12 | 100% | 100% |
| Short, names a dish or drink | counted | 8 | 100% | 50% |
| Short, about the staff | counted | 8 | 83.3% | 62.5% |
| Short, about price, portion, wait or place | counted | 8 | 100% | 87.5% |
| Reward for a review | freebie | 12 | 100% | 75% |
| Reward for a review, in under 5 words | freebie | 4 | 100% | 75% |
| Trap, free but not for a review | counted | 8 | 100% | 87.5% |
| Trap, event or request with no reward | counted | 4 | 100% | 100% |
| Trap, vague but 5 words or more | counted | 4 | 100% | 100% |

### Tuning reviews the AI got wrong

3 of 80 went wrong at least once. This lists up to 15, worst first.

| Review | Right label | AI said | Wrong in |
|---|---|---|---|
| Friendly staff | counted | low-detail | 2 of 3 |
| Thanks Kumar! | counted | low-detail | 1 of 3 |
| Boss remembers regulars | counted | low-detail | 1 of 3 |
