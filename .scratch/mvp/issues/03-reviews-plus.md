# 03. Label reviews and calculate Reviews+

Status: ready-for-agent
Blocked by: 02
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 2, 6.10
Needs from owner: Claude API key in `.env`

## What to build

Label each review as blank, low-detail, freebie or counted, then calculate Reviews+. Explain the rating rules as they are written, since the owner must be able to explain them.

## Acceptance criteria

- [ ] Blank, low-detail and freebie reviews are excluded at every star level
- [ ] "Nice!" is excluded and "Laksa too salty" counts; non-English reviews are translated before counting words
- [ ] A free birthday dessert or an unrelated 1-for-1 deal is not a freebie
- [ ] The rating is the mean of the newest 50 counted reviews, to one decimal place, with the count and date range
- [ ] 20 to 49 counted reviews uses all of them; fewer than 20 gives "Not enough data" and no number
- [ ] One freebie review from the last 12 months sets the "Freebies for reviews" label, with no points deducted
- [ ] AI cost is estimated first and the run stops if it is over the configured limit (default US$10 a month)
- [ ] Prints Reviews+ for all 20 places and how many have 20 or more counted reviews
