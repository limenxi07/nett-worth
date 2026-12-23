# 22. Publish the data for AI agents

Status: ready-for-agent
Blocked by: 14, 19, 20, 21
Slice: 4
Spec: `.scratch/mvp/spec.md`, story 12, 6.4
Needs from owner: None

## What to build

Publish the derived data with a schema and a plain-language guide.

## Acceptance criteria

- [ ] `/data/places.json` holds every place and all derived fields, readable without an account
- [ ] `/data/schema.json` describes each field and its units, and the published data validates against it on every build
- [ ] `/llms.txt` explains the data and links to both files
- [ ] No exclusion tallies, review text, reviewer names or photos are included
