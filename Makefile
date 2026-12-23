.PHONY: install test typecheck listings trial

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
