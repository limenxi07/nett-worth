# Nett Worth

**See what a meal in the Singapore CBD really costs.**

Live at **[nett-worth.pages.dev](https://nett-worth.pages.dev)**. It is free, needs no account, and is made for a phone.

<!-- DEMO VIDEO: put it here once the new design (ticket 27) is live, and delete the line below. -->
> 🎬 **Demo video:** to be added here.

A menu price in Singapore often leaves out service charge and GST, so a $10.00++ dish costs $11.99. Ratings are raised by blank reviews and by reviews given in exchange for a freebie. Nett Worth puts the answers in one place:

- **Nett menus and typical spend**, with charges included
- **Reviews+**, a stricter rating from the newest reviews that say something, with dishes to order and to skip
- **Travel time** by MRT and on foot, from any station or address
- **Aircon, CDC vouchers, peak times, opening hours and date night**, with filters for most of them

It covers **20 trial places** around Raffles Place, Telok Ayer and Tanjong Pagar for now. The first full run will cover up to 200. If there is not enough to go on, the app says "Unknown" instead of guessing, and it labels its estimates.

## How it works

```mermaid
flowchart TB
  sources["Google Maps, websites,<br/>CDC voucher list, OneMap"] --> mac
  subgraph mac["On the owner's Mac (Python)"]
    direction TB
    collect["Collect"] --> raw["Raw reviews and photos,<br/>never published"]
    raw --> ai["Claude labels them"]
    ai --> db[("SQLite")]
    collect --> db
    db --> rules["Rules work out prices,<br/>ratings and labels"]
  end
  mac --> pages
  subgraph pages["On Cloudflare Pages"]
    files["Public data files"] --> app["App (React,<br/>MapLibre)"]
    files --> mcp["/mcp<br/>MCP connector"]
    app <--> start["/api/start<br/>finds addresses"]
  end
  start <--> onemap["OneMap, live"]
  mcp <--> onemap
  mcp <--> assistant["AI assistants"]
```

- **AI reads, rules decide.** Claude copies dishes and prices from menus, and labels what each review says. Ordinary code with tests then works out nett prices, ratings and aircon. The AI gets no tools, so an instruction hidden in a review cannot make it do anything.
- **The published app calls no AI.** It reads data files that were built beforehand, so it has no AI cost and needs no database.
- **The MRT router is this project's own.** It runs Dijkstra's algorithm from every station when the data is built, and the app only looks up the answers. Its ride times between neighbouring stations come from OneMap.
- **The app and the MCP connector share the same code** for filters, sorting and travel time, so they give the same results.
- **The map** uses OneMap's tiles, which the browser loads directly.

The words used in the code are in [GLOSSARY.md](GLOSSARY.md), and the full spec is in [.scratch/mvp/spec.md](.scratch/mvp/spec.md).

## Engineering at a glance

A full-stack project, from data collection to a deployed web app and an API for AI agents.

| Area | What is used here |
|---|---|
| Front end | React, TypeScript (strict), Vite and MapLibre. Mobile-first and responsive, with the map code-split so that the list loads without it |
| Back end | Serverless functions on Cloudflare Pages: a JSON API and an MCP server, with input validation, rate limiting and timeouts |
| Data pipeline | An ETL pipeline in Python with SQLite and SQL. Runs can stop and resume without paying twice, and output is validated against a JSON Schema |
| API integration | OneMap and Apify over REST, with authentication, throttling and error handling |
| AI engineering | Prompt engineering, structured outputs, multimodal input (text, photos and PDFs), LLM evaluation, model selection and cost control |
| Algorithms | A weighted graph, and Dijkstra's algorithm with a priority queue, precomputed so that the app only does lookups |
| Automated testing | Unit and integration tests with pytest and Vitest, end-to-end tests with Playwright in Chromium and WebKit, and mypy in strict mode |
| DevOps | Git, continuous integration with GitHub Actions, Docker for the scraper, and one-command builds and deployment |
| Security and privacy | Secrets kept on the server and out of Git, least privilege for the AI, and automated checks for private data |

## Does it work?

These are the final scores. Where prompts were improved on examples, the score is from other examples kept aside. The full reports, with every caveat, are [AI](eval/report.md), [whole journeys](eval/journeys.md) and [MRT router](eval/mrt.md).

### Tests with known answers

| Test | Score | Pass mark | Size |
|---|---|---|---|
| Menu prices, clean images | 100% | 95% | 163 prices, 10 images |
| Menu prices, distorted images | 100% | 85% | 167 prices, 10 images |
| Freebie and low-detail reviews | 100% | 90% | 20 reviews |
| Dish opinions, SemEval-2014 | 89.5% | 80% | 275 dishes found, of 346 |
| Dish opinions, DimABSA | 93.9% | 80% | 443 dishes found, of 564 |
| Aircon | 92.3% | 85% | 12 of 13 right, 7 more Unknown |
| Date night (a word rule, no AI) | 95% | 80% | 19 of 20 places |

Read these with care:

- **The menus and the freebie reviews were made for the test.** The menus are easier than real photos, and the reviews are tidier than real ones.
- **Several sets are small.** One wrong answer would move the freebie or date night score by 5 points, and aircon by about 8.
- **Dish opinions count only the dishes the AI found.** If a missed dish counts as wrong, the scores are 71.1% and 73.8%. Neither dataset is about Singapore food, and the AI may have seen the reviews in training.
- **A simple method without AI** scored 70% on the freebie reviews, and 65.5% and 76.5% on dish opinions. Always answering "positive" would score 73.1% and 79.9% on those.
- **The aircon and date night rules changed after a score was seen,** so those two are not fully independent tests. The aircon answers come from the kind of building, and nobody visited.

### Agreement between two AI models

**This is not accuracy.** Two Claude models read the same real menus or reviews separately, and nobody checked who was right. Both can be wrong in the same way.

| Test | Agreement | Pass mark | Size |
|---|---|---|---|
| Real menu photos | 90.4% | 90% | 747 prices, 30 files |
| Restaurants' websites | 98.7% | 90% | 868 prices, 41 files |
| Dish opinions, trial places | 77.3% | None | 1346 dish mentions |

Both menu tests failed at first. They passed after the rule for matching dish names was changed, once the scores had been seen.

### Travel times against OneMap

| Test | Result | Pass mark | |
|---|---|---|---|
| Whole journeys, within 10 minutes | 94 of 100 | 80% | Passed |
| MRT router, within 5 minutes | 194 of 200 | 98% | **Missed**, at 97% |

- **Whole journeys** are not fully independent, because the app also asks OneMap for the way to the first station and the walk from the last.
- **The router** is compared with OneMap's fastest route, which sometimes means timing the router's own route in OneMap. Against OneMap's own answers alone, 162 of 200 are within 5 minutes. The owner chose to put it live at 97%.

A [chart](eval/ratings.svg) also compares Reviews+ with Google's rating for every place. It has no pass mark, because neither rating is the right answer.

## Built with agentic coding

Nett Worth was built with [Claude Code](https://claude.com/claude-code) as the coding agent. The owner set the direction and made the product decisions. Each practice below can be checked in this repository:

- **Spec-driven development.** A [written spec](.scratch/mvp/spec.md) was split into over 30 [tickets](.scratch/mvp/issues), each with acceptance criteria. A 20-place trial had to pass before the rest was built.
- **Context engineering.** [CLAUDE.md](CLAUDE.md) holds the commands, limits and working rules, and [GLOSSARY.md](GLOSSARY.md) fixes the vocabulary. Each ticket logs its results, surprises and decisions, so a new session can carry on from it.
- **Parallel agents.** Independent tickets run in separate Claude Code sessions, each with its own Git worktree and branch.
- **Human-in-the-loop.** The agent stops for the owner before it spends money or starts the first full run. The owner also settles doubtful data on a [review screen](nettworth/review_screen.py), and those answers win over the AI's.
- **Eval-driven development.** Prompts and models are chosen by [evaluation](eval/report.md), with baselines and examples kept aside. A cheaper model left out many dishes on menus, so a stronger one reads those, and the cheaper one reads reviews.
- **Guardrails.** There are limits on spending and AI calls, no tools for any AI that reads scraped text (against prompt injection), and builds that fail if private data would be published.
- **AI code review and CI.** Reviews of finished tickets found real bugs, such as [five in travel time](.scratch/mvp/issues/17-travel-time.md), which were then fixed. Every push runs the tests, type checks and phone-size browser tests.
- **Tool building with MCP.** The project also ships its own [MCP connector](app/server/mcp.ts), so that other AI agents can use it.

## Where the data comes from

| Data | Source |
|---|---|
| Listings and opening hours | Google Maps, through an [open-source scraper](https://github.com/gosom/google-maps-scraper) |
| Reviews and their photos | Google Maps, through a scraper on Apify |
| Menus | Those photos, and places' own websites |
| CDC vouchers | GovTech's list on [CDC Vouchers GoWhere](https://www.gowhere.gov.sg/cdcvouchers), used with its permission, and reviews |
| Addresses, walks, ride times and map | [OneMap](https://www.onemap.gov.sg) |
| Walks between trains | A public spreadsheet of ones people timed on foot ([details](mrt_transfers.yaml)) |

**The scraping trade-off.** Scraping Google Maps breaks Google's terms. Google could block it, ask for data to be removed, or take action. The owner accepted that risk for a small project, because much of this is not on places' own websites: for all 8 hawker stalls in the trial, the menu came from customers' photos. These rules lower the risk, but do not remove it:

- **Review text, reviewer names and photos are never published,** in the app, its data or this repository. Only facts worked out from them are. The build fails if a file has a field for any of them.
- **Raw data is saved only on the owner's Mac,** and sent to Claude to be read. The trial's is kept for testing. A full run deletes its own once it succeeds.
- **It never scrapes while signed in, and never tries to get around a block.** It stops instead.

**What can be wrong.** The data is a snapshot, not live, and each group of facts shows its date. The trial's opening hours are from Christmas week. AI read the menus, and an old photo can show an old price. Check with the place before you rely on it.

## Run it yourself

The results are in this repository, so the app runs with the real places and needs no login.

You need Git, `make`, [Node.js](https://nodejs.org) 26 and [uv](https://docs.astral.sh/uv/), which also installs Python. This was checked on a Mac. The same tests run on Linux for every push.

```bash
git clone https://github.com/limenxi07/nett-worth.git
cd nett-worth
make install
make app
```

Then open the address it prints, usually <http://localhost:5173>. Press Ctrl-C to stop.

`make install` also downloads two test browsers, Chromium and WebKit. The map's background needs an internet connection.

**What does not work without a login:** searching for an address says it is not working, and starting from your own location gives a "rough estimate". Starting from any MRT or LRT station works. To turn on the rest, put a OneMap account in a file named `.env` in the main folder, which Git ignores:

```
ONEMAP_EMAIL=your OneMap email
ONEMAP_PASSWORD=your OneMap password
```

### Which commands need what

| Commands | Need |
|---|---|
| `make app`, `test`, `typecheck`, `build`, `test-browser`, `guide` | Nothing more |
| `make stations`, `stations-check`, `journeys-check` | A OneMap login |
| `make places`, `review`, `date-night`, `ratings-chart` | The owner's `data/` folder, which is not published |
| `make walks` | Both of those |
| `make ratings`, `dishes`, `labels`, `menus`, `eval` | `data/`, and Claude Code signed in to a Claude plan. They use up its allowance |
| `make listings` | Docker. It scrapes Google Maps |
| `make reviews` | An Apify token. It scrapes Google Maps, and **spends Apify credit** |
| `make refresh` | All of the above. It updates every place, and stops first if its estimate is over [limits.yaml](limits.yaml) |
| `make deploy` | The owner's Cloudflare login |

The [Makefile](Makefile) explains every command.

## Ask it from an AI assistant

Assistants can search the places through a read-only [MCP](https://modelcontextprotocol.io) connector, with no login or key:

```
https://nett-worth.pages.dev/mcp
```

- **Claude:** open [Connectors](https://claude.ai/customize/connectors), choose "Add custom connector", paste the address and choose no sign-in.
- **Claude Code:** run the command below.

```bash
claude mcp add --transport http nett-worth https://nett-worth.pages.dev/mcp
```

Then ask something like "Find me an aircon place under $20 nett near Telok Ayer that is open on Saturday." It has two tools: one finds places with the app's own filters, and the other gives everything about one place. Each client can make about 60 requests a minute.

You can also read the data directly: [places.json](https://nett-worth.pages.dev/data/places.json), its [schema](https://nett-worth.pages.dev/data/schema.json) and a [plain guide for AI agents](https://nett-worth.pages.dev/llms.txt).

## Licence

The code is under the [MIT licence](LICENSE). **The data is not:** see [what the licence leaves out](DATA-LICENCE.md). In particular, GovTech's permission to use its CDC voucher list is for this app only.
