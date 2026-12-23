# 19. Show and filter by aircon

Status: ready-for-agent
Blocked by: 08, 13, 18
Slice: 3
Spec: `.scratch/mvp/spec.md`, stories 6 and 10
Needs from owner: None

## What to build

Show the aircon answers that `make refresh` (ticket 13) already stores. Nothing is labelled here, because the raw reviews and photos are gone.

## Acceptance criteria

- [ ] Shows Yes, No, Partial or Unknown with the evidence count, e.g. "3 reviews, 2 photos"
- [ ] The aircon filter works with the others and reports hidden unknowns
- [ ] Uses stored labels only, with no new scraping or AI cost
- [ ] Shows when the aircon answer was last updated
- [ ] Reports the share of places with an answer other than Unknown, against the 60% success measure
