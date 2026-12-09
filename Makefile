# Common development commands. Configuration comes from .env (see .env.example).
.PHONY: help setup env db-init db-seed db-reset dev dev-backend dev-frontend \
        test test-backend test-frontend test-e2e lint typecheck build verify screenshots config

PY := backend/.venv/bin/python

help: ## List available commands
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

setup: ## Install backend + frontend dependencies and Playwright Chromium
	scripts/setup.sh --with-browsers

env: ## Create a worktree-specific .env (ports + database derived from path)
	scripts/configure-environment.sh

config: ## Show the backend's effective configuration
	cd backend && .venv/bin/python -m app.cli show-config

db-init: ## Create database tables (no data)
	cd backend && .venv/bin/python -m app.cli init-db

db-seed: ## Seed demonstration data into an empty database
	cd backend && .venv/bin/python -m app.cli seed

db-reset: ## Delete, recreate and seed the configured database
	cd backend && .venv/bin/python -m app.cli reset-db

dev: ## Run backend and frontend together
	scripts/dev.sh

dev-backend: ## Run the API with auto-reload
	cd backend && .venv/bin/python -m app.cli serve --reload

dev-frontend: ## Run the Vite dev server
	cd frontend && npm run dev

test: test-backend test-frontend test-e2e ## Run all test suites

test-backend: ## Backend tests (isolated temporary databases)
	cd backend && .venv/bin/python -m pytest

test-frontend: ## Frontend unit/component tests
	cd frontend && npm test

test-e2e: ## Playwright E2E tests (starts isolated servers + database)
	cd frontend && npx playwright test

lint: ## Ruff + ESLint
	cd backend && .venv/bin/python -m ruff check . && .venv/bin/python -m ruff format --check .
	cd frontend && npm run lint

typecheck: ## TypeScript type checking
	cd frontend && npm run typecheck

build: ## Production frontend build
	cd frontend && npm run build

verify: ## Run every baseline check
	scripts/verify.sh

screenshots: ## Regenerate docs/screenshots with Playwright
	cd frontend && npm run screenshots
