#!/usr/bin/env bash
# Run every baseline check: lint, type checks, unit tests, build and E2E tests.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"

step() { printf '\n==> %s\n' "$1"; }

step "Backend lint (ruff check)";          (cd "$ROOT/backend" && "$PY" -m ruff check .)
step "Backend format check (ruff format)"; (cd "$ROOT/backend" && "$PY" -m ruff format --check .)
step "Backend tests (pytest)";             (cd "$ROOT/backend" && "$PY" -m pytest -q)
step "Frontend lint (eslint)";             (cd "$ROOT/frontend" && npm run --silent lint)
step "Frontend type check (tsc)";          (cd "$ROOT/frontend" && npm run --silent typecheck)
step "Frontend unit tests (vitest)";       (cd "$ROOT/frontend" && npm run --silent test)
step "Frontend production build (vite)";   (cd "$ROOT/frontend" && npm run --silent build)
step "End-to-end tests (playwright)";      (cd "$ROOT/frontend" && npx playwright test)

printf '\nAll checks passed.\n'
