# 03. Label reviews and calculate Reviews+

Status: ready-for-agent
Blocked by: 02
Slice: 0
Spec: `.scratch/mvp/spec.md`, story 2, 6.10
Needs from owner: None. Uses Claude Code signed in to the owner's Pro plan

## What to build

Label each review as blank, low-detail, freebie or counted, then calculate Reviews+. Explain the rating rules as they are written, since the owner must be able to explain them.

## Acceptance criteria

- [ ] Blank, low-detail and freebie reviews are excluded at every star level
- [ ] "Nice!" is excluded and "Laksa too salty" counts; non-English reviews are translated before counting words
- [ ] A free birthday dessert or an unrelated 1-for-1 deal is not a freebie
- [ ] The rating is the mean of the newest 50 counted reviews, to one decimal place, with the count and date range
- [ ] 20 to 49 counted reviews uses all of them; fewer than 20 gives "Not enough data" and no number
- [ ] One freebie review from the last 12 months sets the "Freebies for reviews" label, with no points deducted
- [ ] All AI calls go through one module, which runs `claude -p` on the Pro plan with no tools. It refuses to run if `ANTHROPIC_API_KEY` is set, because that would be billed
- [ ] Prints how many AI calls it will make first. If the plan's usage limit is reached, it stops with a clear message, keeps the labels already made, and does not repeat them next time. Tested
- [ ] Prints Reviews+ for all 20 places and how many have 20 or more counted reviews

## Comments

**23 December 2026: AI choice.** The owner chose the Pro plan through Claude Code for the trial, and wants to be asked before any other use of AI.

- **Tried on real data:** Claude Haiku 5.5 labelled 20 reviews in one 6-second call, and described 4 photos in 12 seconds, including a menu board with 24 readable prices. Accuracy was not checked; that is ticket 04.
- At 20 reviews a call, the 1,200 trial reviews need about 60 calls. How much of the plan's allowance that uses is unknown.
- **What worked:** `claude -p --model claude-haiku-5-5 --tools "" --safe-mode --strict-mcp-config --no-session-persistence --json-schema ...`, with photos sent as base64 through `--input-format stream-json`.
- Anthropic says `claude -p` counts towards plan limits, but has paused a change to that, so it may not last: https://support.claude.com/en/articles/15036540
