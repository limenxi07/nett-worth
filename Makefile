.PHONY: install test typecheck listings trial reviews ratings eval eval-final clean-raw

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

# Test the AI on examples with known answers and write eval/report.md. Use while improving prompts.
eval:
	uv run python -m nettworth.evaluate

# The same, plus the examples kept aside for the final score. Do not improve prompts to suit them.
eval-final:
	uv run python -m nettworth.evaluate --final

# Delete raw reviews and photos, after asking. Records in SQLite are kept.
clean-raw:
	uv run python -m nettworth.raw
