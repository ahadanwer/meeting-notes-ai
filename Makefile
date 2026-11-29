.DEFAULT_GOAL := help
.PHONY: help install lint format typecheck test test-integration cov check run serve docker-build docker-up docker-down clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

install: ## Install deps (incl. dev) and git hooks
	uv sync
	-uv run pre-commit install

lint: ## Lint and check formatting
	uv run ruff check .
	uv run ruff format --check .

format: ## Auto-format and fix lint
	uv run ruff format .
	uv run ruff check --fix .

typecheck: ## Static type checking
	uv run mypy

test: ## Unit tests (no network, no API keys)
	uv run pytest

test-integration: ## Tests against real providers (needs Ollama and/or keys)
	uv run pytest -m integration

cov: ## Unit tests with coverage report
	uv run pytest --cov --cov-report=term-missing --cov-report=xml

check: lint typecheck cov ## Everything CI runs

serve: ## Run the HTTP API with auto-reload
	uv run meeting-notes serve --reload

docker-build: ## Build the container image
	docker build -t meeting-notes-ai:local .

docker-up: ## Start API + Ollama with docker compose
	docker compose up -d --build

docker-down: ## Stop the compose stack
	docker compose down

clean: ## Remove caches and build output
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage coverage.xml dist build
