# 21. Show when places are crowded

Status: ready-for-agent
Blocked by: 11, 13
Slice: 3
Spec: `.scratch/mvp/spec.md`, story 7, 6.9
Needs from owner: None

## What to build

Show busy periods from popular times, falling back to review mentions.

## Acceptance criteria

- [ ] With popular times, shows the two busiest days and their peak hours, where a peak is 80% or more of the busiest hour. Unit tested
- [ ] Otherwise, 3 or more reviews mentioning queues at the same mealtime show e.g. "Reviews mention queues at lunch"
- [ ] Otherwise shows "Unknown"
- [ ] Never described as live
