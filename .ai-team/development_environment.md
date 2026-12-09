# Development environment

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

- Requirements: Python 3.12+, Node.js 20.12+ / npm 10+, macOS/Linux shell; optional Docker Compose v2.
- Setup: `scripts/setup.sh --with-browsers` (creates `backend/.venv` from `requirements-dev.txt`, `npm ci` in frontend, Playwright Chromium). Equivalent: `cd backend && python -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt`; `cd frontend && npm ci`.
- Env: `.env.example` → `.env`, or `scripts/configure-environment.sh` for per-worktree ports/DB/secret.
- DB: `make db-reset` (recreate + seed), `make db-init`, `make db-seed`.
- Run: `make dev` (backend :8000 + Vite :5173 with /api proxy), or `make dev-backend` / `make dev-frontend`.
- Checks: `make lint` (ruff check + ruff format --check + eslint), `make typecheck` (tsc -b --noEmit), `make build`, `make test-backend` (pytest), `make test-frontend` (vitest run), `make test-e2e` (Playwright, needs browsers), `make verify` / `scripts/verify.sh` (all, including E2E).
- Note: `make test` and `scripts/verify.sh` include Playwright E2E, which requires installed Chromium and free E2E ports.
- CI: Unknown (no CI config in repo).
