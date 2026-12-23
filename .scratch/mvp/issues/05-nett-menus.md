# 05. Read menus and calculate nett prices and typical spend

Status: ready-for-agent
Blocked by: 02
Slice: 0
Spec: `.scratch/mvp/spec.md`, stories 4 and 5, 6.5, 6.6
Needs from owner: None

## What to build

Choose the best menu photos, read dishes and prices, apply the charge rules and calculate typical spend for the trial places.

## Acceptance criteria

- [ ] Uses the newest photo with at least 3 priced items, plus other photos posted within 90 days of it; undated photos only when no dated one qualifies
- [ ] If a dish appears twice, the newest price is used
- [ ] Every row of the charges table in section 6.5 is unit tested; a $10.00 "++" dish gives $11.99
- [ ] Unclear charges give both prices
- [ ] Typical spend needs at least 3 priced mains and uses the 25th and 75th percentile main plus the median drink, rounded to the dollar
- [ ] With no drink prices, it uses mains only and says so; unclear charges give low without and high with charges
- [ ] Google's price range is used only when the menu gives none; ranges that do not overlap give "Prices may have changed"
- [ ] Prints menus for the trial places and how many of the 20 are readable
