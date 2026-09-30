.PHONY: install-dev test run

install-dev:
	uv sync

test:
	uv run pytest -v

run:
	uv run python examples/server.py
