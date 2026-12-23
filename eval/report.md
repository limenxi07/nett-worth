# AI evaluation

Model: claude-haiku-5-5 for reviews, claude-sonnet-5-6 for menus. Run on 2026-12-24. This is a final run: where answers are known, scores come from examples kept aside while prompts were improved.

| AI task | Score | Pass mark | Result |
|---|---|---|---|
| Reading generated menus | 100% of 163 prices on clean images, 100% of 167 on distorted ones, kept aside | 95% clean, 85% distorted | Pass |
| Reading real menu photos | 84.7% agreement on 784 prices in 30 files | 90% agreement | Fail |
| Reading restaurants' websites | 84.7% agreement on 927 prices in 41 files | 90% agreement | Fail |
| Freebie and low-detail reviews | 100% on 20 reviews kept aside | 90% accuracy | Pass |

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

claude-sonnet-5-6 read 742 prices and claude-opus-5-6 read 707. Of the dishes both models read, 99.8% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Tian Tian Hainanese Chicken Rice | 32 | 62.5% |
| Lao Ban Soya Beancurd | 14 | 100% |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 143 | 81.1% |
| Rojak · Popiah & Cockle (#01-56) | 31 | 93.5% |
| Ah Zhong Roasted Delights | 260 | 79.2% |
| Petite Krumbs | 33 | 90.9% |
| Lin Da Ma @ Amoy Street Food Centre | 11 | 100% |
| James’ Quesadillas & Brunch | 158 | 92.4% |
| Izakaya Unatoto Guoco Tower | 6 | 100% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 3 | 33.3% |
| Upward Taproom Craft Beer Bar, Club Street (Telok Ayer, Chinatown) | 32 | 100% |
| The Wired Monkey SG (The Hole) | 33 | 97% |
| Gong He Guan | 28 | 75% |

### Prices the models read differently

120 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-sonnet-5-6 | claude-opus-5-6 |
|---|---|---|---|
| Tian Tian Hainanese Chicken Rice | 39c77c3460b7 | Condiments (Ginger) $0.30 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | Char Siew + Roasted Pork + Rice Set without Veg (Large) $10.00 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | not read | Char Siew + Roasted Pork + Rice + Veg Set (Without Veg, Medium) $8.00 |
| Rojak · Popiah & Cockle (#01-56) | 9b396b8724b1 | Popiah (Small) $2.00 | Popiah $4.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | Wanton Soup (3 pcs) $1.00 | not read |
| Ah Zhong Roasted Delights | f742c64a7fdf | Braised Mushroom Chicken Feet (2) $6.00 | not read |
| Gong He Guan | 4546f974a030 | Original Gui Ling Gao $8.80 | not read |
| Gong He Guan | 4546f974a030 | not read | 24 Herbs Original Herbal Tea (Bottle) with Cough or Sore Throat Powder $4.20 |
| Tian Tian Hainanese Chicken Rice | dac22a7aedcc | not read | Chicken Gizzard / Liver (Small plate) $3.00 |
| Ah Zhong Roasted Delights | 3e8f01b35794 | Soy Sauce Chicken Roasted Pork Noodle/Rice (1) $5.00 | not read |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Bacon Quesadilla (Ala Carte) $7.00 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Pork Burrito (Garden Salad) $9.00 |
| The Wired Monkey SG (The Hole) | 5a7c3e601884 | Chuga Soju (Single Bottle) $17.00 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 667af4b89a8c | Bean Sprout (Medium) $5.00 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 667af4b89a8c | not read | Bean Sprout (Middle) $5.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | Roasted Duck Roasted Pork Noodle/Rice (1) $5.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Soy Sauce Chicken Roasted Pork Noodle/Rice (2) $8.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Roasted Duck Char Siew Noodle/Rice (3) $10.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | Soy Sauce Chicken Char Siew Noodle/Rice (4) $12.00 | not read |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | 3 Combo Rice/Noodle, Soy Sauce Chicken (3) $12.00 |

## Reading restaurants' websites

Two AI models read the same files, each without seeing the other's answers. This is agreement, not a measure of how often they are right: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models.

A dish that only one model read counts as a disagreement. So does a dish the models named very differently, such as two translations of one Chinese name, even if the price is the same.

These are all the menu pages, PDFs and pictures found on the websites of the trial restaurants. There are only a few restaurants, so one unusual menu moves the score a lot.

claude-sonnet-5-6 read 859 prices and claude-opus-5-6 read 853. Of the dishes both models read, 100% have the same price.

| Place | Prices | Agreement |
|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 187 | 77% |
| Izakaya Unatoto Guoco Tower | 219 | 95.4% |
| Bar-Roque Grill | 128 | 72.7% |
| Shukuu Japanese Izakaya and Bar | 170 | 75.3% |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 223 | 94.6% |

### Prices the models read differently

142 in total. This lists up to 20, spread over the files. Neither model is known to be right.

| Place | File | claude-sonnet-5-6 | claude-opus-5-6 |
|---|---|---|---|
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | Wood Fire Bread, Sicilian Evo, Wild Oregano $18.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | Diavola (4 Slices) $29.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | Frittelle $18.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | not read | Pork Chop (Maiale) $46.00 |
| Fortuna - Italian Pizza & Pasta Restaurant | 66898484e3fc | not read | Caponata Pizza (4 Slices) $22.00 |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | Amarene della Valpolicella, Veneto (Half Bottle 375ml) $78.00 | not read |
| Fortuna - Italian Pizza & Pasta Restaurant | 49ae3f6b9bf1 | not read | Billecart-Salmon Champagne Rose, FR (Half Bottle) $128.00 |
| Izakaya Unatoto Guoco Tower | d5ff10b27532 | Value Set A (Miso Soup + Small Bowl) $5.00 | not read |
| Bar-Roque Grill | 84fe4fa25bc5 | Alsatian Tarte Flambée (Snails) $24.00 | not read |
| Bar-Roque Grill | 84fe4fa25bc5 | not read | Veggie Tarte Flambée $22.00 |
| Bar-Roque Grill | 56e410452974 | not read | Ribeye Black Angus (Set Lunch Add-on) $25.00 |
| Bar-Roque Grill | faf7ea545f9a | Tigers Prawns Linguine $38.00 | not read |
| Bar-Roque Grill | faf7ea545f9a | not read | Raviole Royan (Main) $32.00 |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Ikkomon Sweet Potato Shochu (Bottle) $118.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Taiga No Itteki Barley Shochu (Glass) $12.00 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | Coke Light $4.50 | not read |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | not read | Chita (Bottle) $178.00 |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | not read | Mugiichi Shochu (Small) $12.00 |
| Shukuu Japanese Izakaya and Bar | eb9c95c985a7 | not read | Torikai Shochu (Large) $138.00 |
| Cenzo: Australian Italian Restaurant & Bar (Club st) | 18698f0ee36d | Iberico Pork Belly, Pineapple Chutney & Apple Verjus (2 Course Lunch Supplement) $5.00 | not read |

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
