# 24. Finish the evaluation report and README

Status: ready-for-agent
Blocked by: 15, 23, 27
Slice: 4
Spec: `.scratch/mvp/spec.md`, section 8.1, 8.2, 10
Needs from owner: Owner records the short demo video

## What to build

Check whole journeys, finish the report and present the project.

## Acceptance criteria

- [x] 100 random start-and-place pairs are compared with OneMap public transport for a weekday 12:00 departure, with at least 80% within 10 minutes
- [x] The report includes a chart of Reviews+ against Google's rating for every place, with no pass mark
- [x] The report gives final scores on the kept-aside test sets
- [ ] The README has the one-line pitch, live link, demo video, architecture diagram, evaluation results, and a plain explanation of the data sources and scraping trade-off
- [ ] A new reader can clone the repository and run the app with real results by following the README

## Comments

**24 December 2026: note from ticket 15.** The GitHub repository is private, so no new reader can clone it yet. Ask the owner before making it public. Its whole history becomes public too, and `nettworth/private_fields.py` checks only the current files, so check the history first. Some commits have the owner's own email address, so ask whether that is acceptable. There is no licence file yet. Then ticket 29 can start.

**24 December 2026: notes from ticket 17.** A first look at 40 random journeys had 39 within 10 minutes of OneMap. For the 100 whole journeys, use other random points. OneMap's own `duration` leaves out the wait for the first bus or train, so count from 12:00 to its `endTime`.

**29 December 2026: part 1, the evaluation, is done.** This ticket was split, because the evaluation needs neither ticket 23 nor 27. Part 2 is the README, architecture diagram and demo video, after both.

| Check | Result | Pass mark |
|---|---|---|
| Whole journeys (`eval/journeys.md`) | 94 of 100 within 10 minutes of OneMap, 72 within 5 | 80 of 100: passed |
| Reviews+ against Google's rating (`eval/ratings.svg`) | 20 places: lower for 10, higher for 7, the same for 3 | None |
| Final scores (`eval/report.md`) | Still those of 24 December | All with a mark passed |

Whole journeys:

- **How:** `make journeys-check` draws 100 pairs and asks the app's own code (`app/server/start.ts` and `app/src/travel.ts`, through `app/eval/run.ts`) and OneMap for each. OneMap's time is from 12:00 to its earliest `endTime`. No screen, server function, router or MRT file was changed.
- **The points:** ticket 17's 40 were a random station, moved up to 0.007 degrees each way, with seed 17. These are drawn the same way with seed 2029, which was committed before any run (`37b8a69`). The first run crashed before giving any score, because of a bug in reading its input. It was fixed, and the seed kept.
- **Where they differ:** the middle journey is 2.3 minutes faster in the app than in OneMap. Of the 6 that are too far, the app is faster in 5. The other, from Keppel, has a direct bus that the app does not look for, which spec 6.3 accepts.
- **Not independent:** the app also asks OneMap for the way to the first station and the walk from the last. The report says so.

The chart:

- **What it shows:** the two ratings mostly agree. The middle gap is -0.05. The biggest are 0.5 lower, for Rojak · Popiah & Cockle and Tian Tian. Nowhere is Reviews+ more than 0.2 higher. No place was left out, because all 20 have enough reviews.
- **Google's rating is not in the app's public data,** so it cannot be drawn from that alone. `make ratings-chart` takes Reviews+ from `places.json` and Google's rating from SQLite, on the owner's Mac, without AI. The picture does publish Google's rating of each place, which the spec's chart cannot avoid.
- **All numbers are in the picture,** so `eval/report.md` stays right when only the chart is drawn again. `make eval` draws it too and writes the same section.
- **At 200 places** names are listed only for the 5 furthest each way. Tried with 196 invented places. Every circle has its places' names, which show if the file is opened by itself in a browser.

Final scores, checked without any AI calls:

- **Nothing they depend on has changed since 24 December.** The prompts, answer formats, test sets and `ai.yaml` are the same as in `0329e95`, and `haiku`, `sonnet` and `opus` still mean Haiku 5.5, Sonnet 5.6 and Opus 5.6. The versions are from Claude Code's own list of models, not from asking each one.
- **Five of the nine sections were worked out again** from saved answers, and came out the same to the letter: real menus, websites, trial places' dishes, aircon and date night. The other four would need 143 AI calls, so they were not run.
- **Not covered by any score:** the prompt that joins dish names (`dish_names.py`) and the extra instructions for reading only new reviews of a place (`KNOWN_NAMES` in `dish_reading.py`). Both changed after the run, and `make eval` has never tested them.

Before making the repository public, every version of every file and every commit message was searched, on all branches and the one pull request:

- **Not found:** the values in `.env`, keys or tokens of common kinds, `.env` files, SQLite or raw data files, photos (the only pictures are the 100 menus this project drew), review text, or SemEval-2014 or DimABSA sentences. Runs of 5 words or more that match a review are only names of dishes and places, and everyday phrases.
- **Reviewers' names** could not be searched for one by one, because none were ever stored. No data file has ever had a field for them.
- **Email addresses:** the owner's Gmail address is the author of 28 commits on `main`, from 23 and 24 December 2026. The other commits have GitHub's private address, and 25 name `noreply@anthropic.com`. No file has a real address in it. Making the repository public shows the Gmail address, and removing it would mean rewriting history.
- **There is no licence file,** so others could read the code but not reuse it.
- **For the owner to check:** "703 Bedok Reservoir Road" is an example address in the code, a test and ticket 17. Change it if it is anyone's home.

What part 2 still needs:

- Tickets 23 and 27, and the owner's demo video.
- The owner's decisions: whether to make the repository public, whether the Gmail address may be seen, and which licence.
- Real results to run the app with: `app/public/data` is committed, so a new reader needs no login, except to search for an address.
- After ticket 13's full run: `make ratings-chart`, and `make journeys-check`, which will then draw from about 200 places, so its pairs will change though its seed does not.

**29 December 2026: notes from ticket 23.** For the architecture diagram: an AI assistant asks `/mcp` (`app/functions/mcp.ts`, then `app/server/mcp.ts`), which uses the same `find.ts`, `travel.ts` and `start.ts` as the app. All of them read the published data files, which are built into the functions, and only `start.ts` asks OneMap. Give its address in the README only once it is live. `connect` and `travel.ts` keep their signatures, so `make journeys-check` is not affected.

**29 December 2026: part 2, the README is written.** `README.md` has everything the criteria ask for except the demo video, which has a marked place near the top. The ticket stays `ready-for-agent`, because it is not finished. No app or pipeline code was changed.

Checked:

- **Fresh clone:** the branch was cloned from GitHub into an empty folder, with empty download caches and no `.env` or `data/`, following only the README. `make install` took 24 seconds and about 1 GB. `make app` showed all 20 real places at phone size. `make test`, `typecheck`, `build` and `test-browser` passed there too.
- **Without a login:** any station works as a starting point. Address search says it is not working, and a device location gives a "rough estimate". The README says so.
- **Without `data/`:** `make places`, `review`, `date-night` and `ratings-chart` stop with an error and change nothing. `date-night` and `ratings-chart` do it with a Python error instead of a sentence saying what is missing.
- **Numbers:** each score was compared with `eval/report.md`, `eval/journeys.md` and `eval/mrt.md`. The README also says that the MRT router missed its 98% mark, that the real menu tests are agreement and not accuracy, and which rules changed after a score was seen.
- **Diagram:** Mermaid, inside the README. It was drawn at 375 px and 900 px wide with Mermaid itself, not on GitHub, so look at it there once.
- **Not tried:** Linux by hand (GitHub's checks run the tests there), and address search with a login in the fresh clone.

Left to do:

- The owner's demo video, after ticket 27. Put it at the `DEMO VIDEO` comment in `README.md`. There are no screenshots, so the new design changes nothing else unless it changes features.
- A new reader cannot clone it until the repository is public.
- After ticket 13's full run, or any `make eval`, `stations-check` or `journeys-check`: update the README's scores, "20 trial places", "all 8 hawker stalls" and the sentence about Christmas week. No test checks them.

For the owner to decide:

- Whether to make the repository public, and whether the Gmail address in 28 old commits may be seen.
- Which licence. The README says that none has been chosen. The CDC voucher answers cannot be under an open one, because GovTech's permission is for this app.
- Whether the README should say how AI coding tools helped to build the project. It does not say either way.

**29 December 2026: the owner's decisions on the README.**

- **The repository may become public,** and the Gmail address may be seen in old commits. Every branch's history was scanned again: no keys, `.env` values or private data files. It stays private until the owner says whether the example address "Blk 703 Bedok Reservoir Road #05-12" is anyone's home, because it is in the history too.
- **Licence:** the owner left the choice open. The code is under MIT (`LICENSE`). The data is under no licence (`DATA-LICENCE.md`), because GovTech's permission is for this app only, and Google, OneMap and the spreadsheet of walks did not give it an open one. `llms.txt` already says the same.
- **AI tools:** the README has a section on how Claude Code was used. Its terms are common in 2026 job adverts, and each one has evidence in this repository. Claude Design is not named, because nothing here shows its use. Add the design work once ticket 27 is on `main`.
- **Public since 29 December 2026.** The owner confirmed that the example address is nobody's home. The history on GitHub was scanned once more just before. The README also has a table of engineering skills, each checked against the code.
