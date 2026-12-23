# 10. Show places on a map and in a list

Status: ready-for-agent
Blocked by: 09
Slice: 1
Spec: `.scratch/mvp/spec.md`, stories 9 and 11, 6.1, 6.4
Needs from owner: Cloudflare account; agree before the first deploy

## What to build

Build the first public version from the trial data: a map, a list and basic details for each place.

## Acceptance criteria

- [ ] The map uses MapLibre with OneMap tiles and the required attribution
- [ ] The map and list show the same places, and tapping a pin opens that place
- [ ] Shows name, cuisines, address with unit number where known, and a Google Maps link
- [ ] Shows hours for each day, "Open now" or "Closed" in Singapore time, and when hours were last updated; missing hours show "Unknown". Tested, including hours past midnight
- [ ] Everything works at 375 px wide without sideways scrolling, tested in Chrome and Safari engines
- [ ] The app's data contains derived fields only
- [ ] Live on Cloudflare Pages
