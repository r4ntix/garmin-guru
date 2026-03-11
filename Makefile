.PHONY: install-dev lint typecheck test build coverage format all clean help

help:
	@echo "Available commands:"
	@echo "  make install-dev   - Create/update the uv-managed development environment"
	@echo "  make lint          - Run ruff linter"
	@echo "  make format        - Run ruff formatter"
	@echo "  make typecheck     - Run pyright type checker"
	@echo "  make test          - Run pytest tests"
	@echo "  make build         - Build sdist and wheel artifacts"
	@echo "  make coverage      - Run pytest with coverage report"
	@echo "  make all           - Run the default verification checks"
	@echo "  make clean         - Clean cache files"

install-dev:
	uv sync --extra dev

lint:
	uv run ruff check src/garmin_cli tests

format:
	uv run ruff format src/garmin_cli tests

typecheck:
	uv run pyright src/garmin_cli

test:
	uv run pytest tests -v

build:
	uv run python -m build --sdist --wheel --no-isolation

coverage:
	uv run pytest tests --cov=garmin_cli --cov-report=term-missing --cov-report=html

all: lint typecheck build

clean:
	rm -rf .pytest_cache/
	rm -rf .ruff_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf .hypothesis/
	rm -rf build/
	rm -rf dist/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
