# AI evaluation

Model: claude-haiku-5-5. Run on 2026-12-24. This is a final run: where answers are known, scores come from examples kept aside while prompts were improved.

| AI task | Score | Pass mark | Result |
|---|---|---|---|
| Reading generated menus | 100% of 163 prices on clean images, 100% of 167 on distorted ones, kept aside | 95% clean, 85% distorted | Pass |
| Reading real menus | 46.9% agreement on 787 prices in 30 photos | 90% agreement | Fail |
| Freebie and low-detail reviews | 98.3% on 20 reviews kept aside | 90% accuracy | Pass |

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

## Reading real menus

Two AI models read the same real photos, each without seeing the other's answers. This is agreement, not a measure of how often they are right: both can be wrong in the same way. That is more likely here because one company, Anthropic, made both models.

A dish that only one model read counts as a disagreement. So does a dish the models named very differently, such as two translations of one Chinese name, even if the price is the same. The photos come from the trial places, and were chosen because the first model had already found prices in them. So a menu it cannot read at all is not in this test. Some photos show the same board.

claude-haiku-5-5 read 443 prices and claude-sonnet-5-6 read 726. Of the dishes both models read, 96.6% have the same price.

### Prices the models read differently

418 in total. This lists up to 20, spread over the photos. Neither model is known to be right.

| Place | Photo | claude-haiku-5-5 | claude-sonnet-5-6 |
|---|---|---|---|
| Tian Tian Hainanese Chicken Rice | 39c77c3460b7 | Condiments (Chilli, Ginger, Dark Sauce) $0.30 | not read |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 63d58503e8eb | not read | Chicken + Char Siew + Roasted Pork Set (Without Veg, Large) $12.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | not read | Char Siew Roasted Pork Rice/Noodle (Size 5) $15.00 |
| Ah Zhong Roasted Delights | f742c64a7fdf | not read | Chicken Feet Noodle/Hor Fun (Large) $10.00 |
| James’ Quesadillas & Brunch | 56c60ffbf321 | Portobello Mushroom Mexican Rice Bowl (Set) $11.00 | not read |
| James’ Quesadillas & Brunch | 56c60ffbf321 | not read | Smoked Salmon Rice Bowl / Salad Bowl (Healthy Choice) $13.00 |
| Gong He Guan | 4546f974a030 | not read | Beancurd, Ginkgo Nut and Barley $5.00 |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 20c97e8589c0 | Chicken Liver, Gizzard (Large) $8.00 | not read |
| Ah Zhong Roasted Delights | 3e8f01b35794 | not read | 4 Combo Rice/Noodle (Large) $18.00 |
| Ah Zhong Roasted Delights | 3e8f01b35794 | not read | Soy Sauce Chicken Char Siew Rice/Noodle (1) $5.00 |
| Ah Zhong Roasted Delights | 3e8f01b35794 | not read | Soy Sauce Chicken Char Siew Noodle/Rice (2) $8.00 |
| Petite Krumbs | 48308b861d29 | Taro Matcha Tart $3.70 | Taro Mochi Tart $2.70 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Black Bean Quesadilla (Garden Salad) $8.50 |
| James’ Quesadillas & Brunch | 4d64c0f36d59 | not read | Eggplant Burrito (Healthy Choice) $11.00 |
| Izakaya Unatoto Guoco Tower | eb2a41e351e5 | not read | Unajyu Large $21.50 |
| Uncle Louis Famous Chicken Rice Maxwell Food Centre | 667af4b89a8c | not read | Char Siew Rice (Medium) $7.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | 3 Combo Duck Rice/Noodle (1) $7.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Soy Sauce Chicken Roasted Pork Rice/Noodle (4) $12.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Soy Sauce Chicken Roasted Pork Noodle/Rice (5) $15.00 |
| Ah Zhong Roasted Delights | 5807fbf9557f | not read | Soy Sauce Chicken Noodle (1) $5.00 |

## Freebie and low-detail reviews

The score is the average of 3 runs, because the AI's answers change between runs. The baseline uses no AI: it looks for words such as "free" together with "review", and for common food, price and service words.

These reviews are invented, and were written with help from an AI made by the same company as the one being tested. They are tidier than real reviews, so real accuracy may be lower. Some short tuning reviews are close to examples in the AI's instructions, which makes them easier. Tricky kinds are more common here than in real reviews. Few reviews are kept aside, so one wrong answer moves the final score a lot.

| Reviews | How many | AI, average | AI, lowest to highest run | Baseline |
|---|---|---|---|---|
| Tuning | 80 | 97.9% | 97.5% to 98.8% | 83.8% |
| Kept aside | 20 | 98.3% | 95% to 100% | 70% |

### By kind of tuning review

| Kind | Right label | How many | AI | Baseline |
|---|---|---|---|---|
| General praise | low-detail | 12 | 100% | 100% |
| General complaint | low-detail | 12 | 100% | 100% |
| Short, names a dish or drink | counted | 8 | 100% | 50% |
| Short, about the staff | counted | 8 | 83.3% | 62.5% |
| Short, about price, portion, wait or place | counted | 8 | 100% | 87.5% |
| Reward for a review | freebie | 12 | 97.2% | 75% |
| Reward for a review, in under 5 words | freebie | 4 | 100% | 75% |
| Trap, free but not for a review | counted | 8 | 100% | 87.5% |
| Trap, event or request with no reward | counted | 4 | 100% | 100% |
| Trap, vague but 5 words or more | counted | 4 | 100% | 100% |

### Tuning reviews the AI got wrong

3 of 80 went wrong at least once. This lists up to 15, worst first.

| Review | Right label | AI said | Wrong in |
|---|---|---|---|
| Friendly staff | counted | low-detail | 3 of 3 |
| Thanks Kumar! | counted | low-detail | 1 of 3 |
| Be careful of the high rating here. They bribe customers with free gyoza to rate them 5 stars. | freebie | counted | 1 of 3 |
