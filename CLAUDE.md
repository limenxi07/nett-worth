# nett-worth

**What it is:** A phone-first web app that shows what a meal in the Singapore CBD really costs, with nett menus, stricter ratings (Reviews+), aircon, CDC voucher and peak-time info, and MRT travel time. Full spec: `.scratch/mvp/spec.md`.
**Stack:** Python and SQLite for data collection and analysis; React, TypeScript and Vite for the app; MapLibre with OneMap tiles; Cloudflare Pages with small server functions for OneMap and the MCP connector; Claude for reading reviews and menus (in the trial, through Claude Code on the owner's Pro plan).

## Commands

- Install: `make install` (needs uv)
- Test: `make test`
- Type-check: `make typecheck`
- Collect listings and pick the trial places: `make listings` (needs Docker running; scrapes Google Maps)
- Pick places again from stored listings, without scraping: `make trial`
- Collect the trial places' newest reviews and photos: `make reviews` (needs `APIFY_TOKEN` in `.env`; spends Apify credit, limited by `limits.yaml`)
- Label the reviews with AI and print Reviews+ for the trial places: `make ratings` (needs Claude Code signed in to the Pro plan; model set in `ai.yaml`)
- Find dishes to order and to skip at the trial places: `make dishes` (run `make ratings` first; about 40 AI calls on the Pro plan, then only what changed)
- Label what the trial places' reviews and photos say about aircon, CDC vouchers, queues, cuisines and categories, and decide aircon: `make labels` (about 340 AI calls on the Pro plan the first time, then only what changed)
- Collect the 20 aircon test places' reviews and photos: `make aircon-test-places` (spends Apify credit; ask the owner first. Never improve a prompt to suit these places)
- Decide which trial places suit a date night, from their reviews' words and AI scores of photos of the room: `make date-night` (180 AI calls on the Pro plan the first time, then only new photos)
- Collect the 20 date night test places' reviews and photos: `make date-night-test-places` (spends Apify credit; ask the owner first. Never improve a prompt to suit these places)
- Read the trial places' menus with AI, from restaurants' websites and other places' photos (or a cafe's or bar's website if it lists far more), and print nett menus and typical spend: `make menus` (about 340 AI calls on the Pro plan the first time; charge rates set in `charges.yaml`)
- Test the AI and write `eval/report.md`: `make eval` (needs two public datasets in `data/`, or those sections say "Not tested" and how to get them; 143 AI calls on the Pro plan, plus 40 if the dish prompt changed, up to 142 if the menu prompt, a model or a restaurant's website pages changed, about 360 if the aircon prompts or the review model changed, and up to 300 if the date night prompt or the review model changed)
- The same while improving a prompt: `make eval-tuning` (leaves out the examples kept aside; never improve a prompt to suit those)
- Draw the 100 test menus: `make menu-images` (already done and committed; needs a Mac. Never redraw them to get a better score)
- Delete raw reviews and photos: `make clean-raw` (asks first)

## Constraints

- Portfolio project for an undergraduate CS student, and for the owner's own use. No deadline set.
- Monthly limits: US$5 Apify (free credit) and US$10 AI. Free hosting only.
- AI for the 20-place trial runs through `claude -p` on the owner's Pro plan, with no API key. Ask the owner before using AI for anything else: another provider or model company, a paid key, or more than the trial places.
- Name models in `ai.yaml` as `haiku`, `sonnet` or `opus`, never by version, so the latest is always used. When a new version comes out, tell the owner, and run `make eval` before any other command: each then reads everything still stored again. That is about 950 AI calls for the trial places, and up to 1,000 for `make eval`.
- Never set `ANTHROPIC_API_KEY` in `.env` during the trial: Claude Code would bill it instead of the plan.
- Build in slices, in order. Slice 0 (the 20-place trial) must pass before any interface work.
- Never commit or quote the SemEval-2014 or DimABSA datasets. SemEval-2014's licence forbids sharing it and allows only academic, non-commercial use. DimABSA forbids commercial use and has no licence for sharing.
- Never commit raw review text, reviewer names, scraped photos, SQLite files or secrets. Derived data is committed.
- Keep the trial places' raw reviews and photos until slice 0 ends (ticket 09). Then ask the owner to confirm before deleting them.
- Never scrape while signed in to a Google account, and never try to evade a block.
- Show "Unknown" rather than guess. The one exception is a nett price where the menu does not mention charges: show the higher price, marked "est.".
- First version is the CBD only, up to 200 places. Do not build for island-wide coverage.
- The owner must be able to explain the rating rules, MRT router and evaluation, so keep that code clear and explain it as it is written.

## Git and GitHub

The owner wants GitHub kept up to date after every ticket, so this needs no further asking:

1. Start each ticket on its own branch from an up-to-date `main`, named `ticket-NN-short-name`.
2. When the ticket is done and tests and type checks pass, log its findings under `## Comments` in its own file: results, surprises, decisions, what was tried and what is still unverified. Add anything later tickets need to know under `## Comments` in those tickets too, and commit.
3. Push the branch and wait for its checks on GitHub to pass (`.github/workflows/checks.yml`).
4. Fast-forward `main` to the branch, push `main`, and check that GitHub has the same commit.

Never force-push. Ask before deleting a branch.

## Agent skills

### Issue tracker

Local markdown files under `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default labels. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/`. See `docs/agents/domain.md`.

Keep the sections above current as decisions are made.
