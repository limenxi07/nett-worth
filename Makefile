.PHONY: vouchers walks stations stations-check stations-tuning journeys-check refresh review tidy-raw install test test-browser typecheck app build deploy listings trial reviews ratings dishes labels date-night aircon-test-places date-night-test-places menus places eval eval-tuning ratings-chart menu-images clean-raw guide

install:
	uv sync
	cd app && npm ci && npx playwright install chromium webkit

test: tidy-raw
	uv run pytest -q
	cd app && npm test

# Test the finished app at phone size in Chrome and Safari engines.
test-browser: build
	cd app && npm run test:browser

typecheck:
	uv run mypy
	cd app && npm run typecheck

# Run the app on this computer while working on it. Travel times from an address need the OneMap login in .env.
app: tidy-raw
	cd app && npm run dev

# Build the app into app/dist. Fails if a public file has an Internal field or one not on the list,
# or if places.json does not match schema.json.
build: tidy-raw
	cd app && npm run build

# Put the app online, for anyone to see. Needs `npx wrangler login` once. Run it at the end of each ticket, once its tests pass.
# It runs in app/, because Cloudflare looks for the server function in the functions folder there.
# The limiter goes first, because the server functions ask it how many requests a client has made.
deploy: build
	cd app && npx -y wrangler@4 deploy --config limiter/wrangler.jsonc
	cd app && npx -y wrangler@4 pages deploy dist --project-name nett-worth --branch main

# Write docs/user-guide.docx, a summary of what the live site does. Its words are in docs/user_guide.py. No AI.
guide:
	uv run --no-project --with python-docx python docs/user_guide.py

# Collect, label, check and build all 200 places, then print what changed. Needs Docker running, and APIFY_TOKEN,
# ONEMAP_EMAIL and ONEMAP_PASSWORD in .env. If it stops, run it again to carry on. It does not put the app online.
refresh:
	uv run --env-file .env python -m nettworth.refresh

# Delete the raw reviews and photos of a refresh that did not finish within 7 days. `make test`, `app`, `build`, `places` and `review` run this first.
tidy-raw:
	@uv run python -m nettworth.refresh_run

# Open the screen for settling what the app could not, on this computer only. Ctrl-C stops it.
review: tidy-raw
	uv run python -m nettworth.review_screen

# Scrape listings with gosom (needs Docker running), then pick places.
listings:
	uv run python -m nettworth.collect

# Pick places again from the listings already stored, without scraping.
trial:
	uv run python -m nettworth.collect --stored

# Collect the newest reviews and photos of the trial places (needs APIFY_TOKEN in .env).
reviews:
	uv run --env-file .env python -m nettworth.collect_reviews

# Label the reviews with AI (Claude Code on the Pro plan), then print Reviews+ for each place.
ratings:
	uv run python -m nettworth.rate

# Find the dishes counted reviews praise or criticise, with AI, then print what to order and skip. Run `make ratings` first.
dishes:
	uv run python -m nettworth.find_dishes

# Label what reviews and photos say about aircon, CDC vouchers, queues, cuisines and categories, with AI, then decide aircon.
labels:
	uv run python -m nettworth.label_places

# Collect the 20 aircon test places' reviews and photos (needs APIFY_TOKEN in .env).
aircon-test-places:
	uv run --env-file .env python -m nettworth.collect_test_places aircon

# Decide from their reviews which trial places suit a date night. Uses no AI.
date-night:
	uv run python -m nettworth.tag_date_night

# Collect the 20 date night test places' reviews (needs APIFY_TOKEN in .env).
date-night-test-places:
	uv run --env-file .env python -m nettworth.collect_test_places date-night

# Read menus with AI from photos, or from websites if there is no photo, then print nett menus and typical spend for each place.
menus:
	uv run python -m nettworth.read_menus

# Write the file the app reads from what is stored in SQLite. Uses no AI.
places: tidy-raw
	uv run python -m nettworth.publish

# Ask OneMap for the walk to each place from its 2 nearest stations (needs ONEMAP_EMAIL and ONEMAP_PASSWORD
# in .env). `make refresh` does this too. Run it after correcting a place's location, then `make places`.
walks:
	uv run --env-file .env python -m nettworth.find_walks

# Fetch the official list of hawkers and shops that take CDC vouchers. `make refresh` does this too.
# Then run `make places`.
vouchers:
	uv run python -m nettworth.merchant_list

# Work out the minutes between all MRT and LRT stations, for the app. Run it after changing mrt.yaml,
# or mrt_by_hand.yaml or mrt_transfers.yaml by hand. It asks OneMap
# only for ride times it has not saved (needs ONEMAP_EMAIL and ONEMAP_PASSWORD in .env).
stations:
	uv run --env-file .env python -m nettworth.mrt_table

# Compare 200 random pairs of stations with OneMap's own times, and write eval/mrt.md.
stations-check:
	uv run --env-file .env python -m nettworth.eval_mrt

# The same on other pairs, without writing the file. Use this while changing mrt.yaml.
stations-tuning:
	uv run --env-file .env python -m nettworth.eval_mrt --tuning

# Compare 100 random journeys in the app, door to door, with OneMap's public transport, and write eval/journeys.md.
# Takes about 3 minutes (needs ONEMAP_EMAIL and ONEMAP_PASSWORD in .env).
journeys-check:
	uv run --env-file .env python -m nettworth.eval_journeys

# Test the AI on examples with known answers and write eval/report.md, with the final scores.
eval:
	uv run python -m nettworth.evaluate

# The same without the examples kept aside. Use this while improving prompts.
eval-tuning:
	uv run python -m nettworth.evaluate --tuning

# Draw Reviews+ against Google's rating for every place, eval/ratings.svg, which eval/report.md shows. Uses no AI.
# Run it after `make refresh` or `make places`.
ratings-chart:
	uv run python -m nettworth.ratings_chart

# Draw the 100 test menus (needs a Mac). Already done: it refuses if they exist, so the test stays fixed.
menu-images:
	uv run python -m nettworth.draw_menus

# Delete raw reviews and photos, after asking. Records in SQLite are kept.
clean-raw:
	uv run python -m nettworth.raw
