# 24. Finish the evaluation report and README

Status: ready-for-agent
Blocked by: 15, 23, 27
Slice: 4
Spec: `.scratch/mvp/spec.md`, section 8.1, 8.2, 10
Needs from owner: Owner records the short demo video

## What to build

Check whole journeys, finish the report and present the project.

## Acceptance criteria

- [ ] 100 random start-and-place pairs are compared with OneMap public transport for a weekday 12:00 departure, with at least 80% within 10 minutes
- [ ] The report includes a chart of Reviews+ against Google's rating for every place, with no pass mark
- [ ] The report gives final scores on the kept-aside test sets
- [ ] The README has the one-line pitch, live link, demo video, architecture diagram, evaluation results, and a plain explanation of the data sources and scraping trade-off
- [ ] A new reader can clone the repository and run the app with real results by following the README

## Comments

**24 December 2026: note from ticket 15.** The GitHub repository is private, so no new reader can clone it yet. Ask the owner before making it public. Its whole history becomes public too, and `nettworth/private_fields.py` checks only the current files, so check the history first. Some commits have the owner's own email address, so ask whether that is acceptable. There is no licence file yet. Then ticket 29 can start.

**24 December 2026: notes from ticket 17.** A first look at 40 random journeys had 39 within 10 minutes of OneMap. For the 100 whole journeys, use other random points. OneMap's own `duration` leaves out the wait for the first bus or train, so count from 12:00 to its `endTime`.
