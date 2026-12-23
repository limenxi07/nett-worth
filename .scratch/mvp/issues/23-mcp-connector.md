# 23. Add the MCP connector

Status: ready-for-agent
Blocked by: 18, 22
Slice: 4
Spec: `.scratch/mvp/spec.md`, story 12, 6.14, 8.2
Needs from owner: None

## What to build

Add a public, read-only connector that uses the shared module from ticket 18.

## Acceptance criteria

- [ ] `find_places` supports every filter and sort in story 10 plus a starting point; `get_place` returns every "Shown" field of one place
- [ ] Reads only the published data files. The build fails if either tool returns an Internal field. Tested
- [ ] 20 filter combinations return the same places in the same order as the app
- [ ] Limited to 60 requests a minute per client
- [ ] A bad request returns a clear error
- [ ] An AI assistant using only the connector correctly answers "aircon place under $20 nett near Telok Ayer that is open on Saturday"
