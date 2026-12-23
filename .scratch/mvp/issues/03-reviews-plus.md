# 03. Label reviews and calculate Reviews+

Status: done
Blocked by: 02
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 2, 6.10
Needs from owner: None. Uses Claude Code signed in to the owner's Pro plan

## What to build

Label each review as blank, low-detail, freebie or counted, then calculate Reviews+. Explain the rating rules as they are written, since the owner must be able to explain them.

## Acceptance criteria

- [x] Blank, low-detail and freebie reviews are excluded at every star level
- [x] "Nice!" is excluded and "Laksa too salty" counts; non-English reviews are translated before counting words
- [x] A free birthday dessert or an unrelated 1-for-1 deal is not a freebie
- [x] The rating is the mean of the newest 50 counted reviews, to one decimal place, with the count and date range
- [x] 20 to 49 counted reviews uses all of them; fewer than 20 gives "Not enough data" and no number
- [x] One freebie review from the last 12 months sets the "Freebies for reviews" label, with no points deducted
- [x] All AI calls go through one module, which runs `claude -p` on the Pro plan with no tools. It refuses to run if `ANTHROPIC_API_KEY` is set, because that would be billed
- [x] Prints how many AI calls it will make first. If the plan's usage limit is reached, it stops with a clear message, keeps the labels already made, and does not repeat them next time. Tested
- [x] Prints Reviews+ for all 20 places and how many have 20 or more counted reviews

## Comments

**23 December 2026: AI choice.** The owner chose the Pro plan through Claude Code for the trial, and wants to be asked before any other use of AI.

- **Tried on real data:** Claude Haiku 5.5 labelled 20 reviews in one 6-second call, and described 4 photos in 12 seconds, including a menu board with 24 readable prices. Accuracy was not checked; that is ticket 04.
- At 20 reviews a call, the 1,200 trial reviews need about 60 calls. How much of the plan's allowance that uses is unknown.
- **What worked:** `claude -p --model claude-haiku-5-5 --tools "" --safe-mode --strict-mcp-config --no-session-persistence --json-schema ...`, with photos sent as base64 through `--input-format stream-json`.
- Anthropic says `claude -p` counts towards plan limits, but has paused a change to that, so it may not last: https://support.claude.com/en/articles/15036540

**23 December 2026: built and run for real. Ticket done.** All 20 places have 20 or more counted reviews, against the 15 that slice 0 needs. Of 1,200 reviews, 884 count, 244 are blank, 72 are low-detail and none are freebies.

- **Lowest count:** Lin Da Ma has 21, so a different answer on two short reviews would leave it with no rating.
- **Cost:** 48 calls, about 1 minute with 8 at once, and about 1% of the plan's 5-hour allowance.
- **Known weakness, for ticket 04:** answers on borderline short reviews change between runs, and some break the instructions. For example, "Rude staff" was left out. Even if every low-detail review were counted, 7 places would move, by 0.1 each. The prompt was not tuned for this, because the test set has to be fixed first.
- **Freebies:** the first run flagged a review that only mentioned an event preview, so the instructions now say that is not enough. Ten invented reviews, including traps, were then labelled correctly in 3 runs out of 3.
- **Labelled again when needed:** editing a review, or changing the instructions or model, makes the next run label it again. To detect this, SQLite keeps a hash of what each label was based on, and no text.
- **Translation:** the scraper's English translations are used. Every review with a detected foreign language had one.
- **Not seen for real:** the plan's limit was never reached, so stopping there is tested only with a simulated error. The owner's account has paid extra usage turned off, so reaching it cannot cost money.
