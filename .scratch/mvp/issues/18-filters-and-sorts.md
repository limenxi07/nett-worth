# 18. Filter, sort and search places

Status: ready-for-agent
Blocked by: 11, 12, 17
Slice: 2
Spec: `.scratch/mvp/spec.md`, story 10
Needs from owner: None

## What to build

Build one shared filtering, sorting and travel-time module and its interface. The MCP connector will use the same module.

## Acceptance criteria

- [ ] Filters by cuisine, maximum nett spend, maximum travel time, minimum rating, open now, and hawker or non-hawker
- [ ] Filters combine and the count updates without reloading
- [ ] Sorts by travel time, rating or price, with missing values last and equal ratings ordered by counted reviews
- [ ] Places with an unknown value are hidden when that filter is on, and the app says how many
- [ ] Search finds places by name or dish
- [ ] The map and list always match
- [ ] The module has no browser dependencies, so the connector can use it
- [ ] Aircon and CDC filters are not shown yet
