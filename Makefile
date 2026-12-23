.PHONY: install test typecheck listings trial reviews ratings dishes labels date-night aircon-test-places date-night-test-places menus eval eval-tuning menu-images clean-raw

install:
	uv sync

test:
	uv run pytest -q

typecheck:
	uv run mypy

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

# Score photos of the trial places' rooms with AI, then decide which suit a date night.
date-night:
	uv run python -m nettworth.score_date_night

# Collect the 20 date night test places' reviews and photos (needs APIFY_TOKEN in .env).
date-night-test-places:
	uv run --env-file .env python -m nettworth.collect_test_places date-night

# Read menus with AI from photos, or from websites if there is no photo, then print nett menus and typical spend for each place.
menus:
	uv run python -m nettworth.read_menus

# Test the AI on examples with known answers and write eval/report.md, with the final scores.
eval:
	uv run python -m nettworth.evaluate

# The same without the examples kept aside. Use this while improving prompts.
eval-tuning:
	uv run python -m nettworth.evaluate --tuning

# Draw the 100 test menus (needs a Mac). Already done: it refuses if they exist, so the test stays fixed.
menu-images:
	uv run python -m nettworth.draw_menus

# Delete raw reviews and photos, after asking. Records in SQLite are kept.
clean-raw:
	uv run python -m nettworth.raw
