# 12. Show the nett menu and typical spend

Status: ready-for-agent
Blocked by: 10
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 4 and 5
Needs from owner: None

## What to build

Add nett prices and typical spend to each place.

## Acceptance criteria

- [ ] Shows dishes with nett prices and the charge rule used
- [ ] Unclear charges show both prices, e.g. "$10.00, or $11.99 if service charge and GST apply"
- [ ] Shows "Menu photo posted: [month year]" or "Photo date unknown", with a warning after 12 months
- [ ] No menu shows "No menu found" and a Google Maps link
- [ ] Typical spend shows its source label, "Prices may have changed" where it applies, or "Unknown"
- [ ] Browser tests cover these at 375 px
