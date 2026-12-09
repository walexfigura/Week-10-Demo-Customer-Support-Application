# Baseline verification report

Executed on 2026-12-09 (macOS, Darwin 25.5.0) with Python 3.12.11, Node.js
v20.12.2 and npm 10.5.0. Every result below was produced by actually running
the listed command; nothing is estimated.

## 1. Dependency installation

| Step | Command | Result |
| ---- | ------- | ------ |
| Clean install (removed `backend/.venv`, `frontend/node_modules`) | `scripts/setup.sh --with-browsers` | ✅ exit 0. Backend venv created with Python 3.12.11 from `requirements-dev.txt`; `npm ci` installed 266 packages from the lockfile; Playwright Chromium installed |
| Dependency audit | `cd frontend && npm audit` | ✅ `found 0 vulnerabilities` |
| Python dependency consistency | `backend/.venv/bin/pip check` | ✅ `No broken requirements found.` |

Note: on Node 20.12 `npm ci` prints an `EBADENGINE` warning because
`eslint-visitor-keys@5.0.1` (a dependency of `typescript-eslint@8.75.0`)
declares Node ≥ 20.19. ESLint ran successfully on 20.12. The older
`typescript-eslint` versions that avoid the warning bring 7 moderate
advisories, so the newer version is kept; Node 20.19+ or 22 LTS is recommended.

## 2. Database initialization and seeding

| Command | Result |
| ------- | ------ |
| `make db-init` | ✅ `Initialized database at …/backend/data/development.sqlite3` |
| `make db-seed` | ✅ Seeded demonstration data |
| `make db-seed` (second time) | ✅ Refused as intended: `Database already contains data. Use python -m app.cli reset-db to recreate it.` |
| `make db-reset` | ✅ Recreated and reseeded |

Seed contents (verified through the API): Organization A (Alder Labs) has 12
tickets: 5 open, 3 pending, 4 resolved. Organization B (Birch Outfitters) has
11 tickets: 5 open, 3 pending, 3 resolved.

## 3. Running application

`make dev` (backend `127.0.0.1:8000`, frontend `127.0.0.1:5173`), then requests
through the Vite proxy:

| Check | Result |
| ----- | ------ |
| `GET :8000/api/health` | ✅ `{"status":"ok"}` |
| `GET :5173/` | ✅ `200 text/html` |
| `POST :5173/api/auth/login` (Org A manager) | ✅ `Alder Labs support_manager` |
| `GET /api/tickets` | ✅ 12 tickets `{open: 5, resolved: 4, pending: 3}` |
| `GET /api/tickets?status=open` | ✅ 5, all open |
| `GET /api/tickets?status=pending` | ✅ 3, all pending |
| `GET /api/tickets?status=resolved` | ✅ 4, all resolved |
| `GET /api/tickets?status=closed` | ✅ 422 |
| `GET /api/tickets` without token | ✅ 401 |
| `POST /api/auth/logout`, then reuse the token | ✅ 204, then 401 |

**Isolated second instance:** while the first stack was running, a second
backend was started with `BACKEND_PORT=8301 DATABASE_PATH=data/isolation-check.sqlite3`.
Ticket 1 was set to `resolved` on the second instance; the first instance
still reported ticket 1 as `open`. ✅

## 4. Automated checks: `scripts/verify.sh` (final run, exit 0)

| Check | Command | Result |
| ----- | ------- | ------ |
| Backend lint | `ruff check .` | ✅ `All checks passed!` |
| Backend format | `ruff format --check .` | ✅ `47 files already formatted` |
| Backend tests | `pytest -q` | ✅ **104 passed** |
| Frontend lint | `npm run lint` (ESLint) | ✅ no errors, no warnings |
| Frontend type check | `npm run typecheck` (`tsc -b --noEmit`) | ✅ no errors |
| Frontend unit tests | `npm test` (Vitest) | ✅ **28 passed** in 6 files |
| Production build | `npm run build` | ✅ built (`dist/assets/index-*.js` ≈ 286 kB, 90 kB gzip) |
| End-to-end tests | `npx playwright test` | ✅ **6 passed** |

Stability: in this checkout the E2E suite passed 6/6 in each of four full runs
after its last change (two `verify.sh` runs and two standalone runs). It also
passed 6/6 in the disposable clean copies (sections 5 and 8).

## 5. Configuration and isolated environments

Run in a disposable copy of the repository:

| Check | Result |
| ----- | ------ |
| `scripts/configure-environment.sh` | ✅ wrote `.env` with path-derived ports (backend 8177, frontend 5350), `DATABASE_PATH=data/clean.sqlite3`, a random 48-hex-character secret, E2E ports and Compose project name |
| Running it again without `--force` | ✅ refused (exit 1) |
| `--name feature-x --backend-port 8222 --frontend-port 5333 --force` | ✅ `make config` showed port 8222 and `data/feature-x.sqlite3`; `make db-reset` created that file |
| E2E in that copy | ✅ Playwright started servers on `.env` ports 18222/15333 with `data/feature-x-e2e.sqlite3`; 6 passed |

During development, `configure-environment.sh` exited silently because of a
`SIGPIPE` under `pipefail` in its secret generation. This was fixed, and the
results above were produced by the fixed script.

## 6. Docker

| Check | Result |
| ----- | ------ |
| `docker compose config -q` | ✅ valid |
| `docker compose --profile test config --services` | ✅ `backend`, `backend-tests`, `frontend`, `frontend-tests` |
| `docker compose up --build` / test profiles | ⚠️ **Not executed.** The Docker CLI (28.5.2) is installed, but the Docker daemon was not running in the verification environment, so no images were built or run. |

## 7. Scope checks on the clean baseline

| Check | Result |
| ----- | ------ |
| No CSV export | ✅ `grep -rniE "csv\|export"` over `backend/app` and `frontend/src` finds only TypeScript `export` keywords. Registered API paths are exactly: `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/health`, `GET POST /api/tickets`, `GET PATCH /api/tickets/{ticket_id}`, `GET POST /api/tickets/{ticket_id}/notes`, `GET /api/users`. No export control exists in the UI (see screenshots). |
| Status indicators not implemented | ✅ `grep -rniE "badge\|pill\|chip\|indicator\|status--"` over `frontend/src` finds nothing. Statuses are rendered as plain text via `formatStatus()`. |
| No AI-team onboarding | ✅ No `.ai-team/`, `CLAUDE.md`, `AGENTS.md` or `.claude/` in the repository. |
| Clean filtering | ✅ The filtering tests and the API checks above pass on the clean baseline. |

## 8. Controlled filtering regression fixture

Validated in disposable copies created from a committed snapshot of this
working tree (`evaluation-fixtures/create-evaluation-copy.sh`):

| Check | Clean copy (`--scenario clean`) | Faulty copy (`--scenario filtering-regression`) |
| ----- | ------------------------------- | ----------------------------------------------- |
| `ticket_service.py` comparison | `Ticket.status == status` | `Ticket.status != status` |
| Backend tests | ✅ 104 passed | ❌ **13 failed, 91 passed** (all failures are status filtering tests, plus create/update tests that verify a ticket appears in the filtered list) |
| Security subset (`test_cross_organization.py`, `test_unauthorized_access.py`) | ✅ 23 passed | ✅ 23 passed (no cross-organization exposure) |
| E2E | ✅ 6 passed | ❌ 1 failed ("filter tickets by each status" step), 5 passed |
| Git history | single commit `Initial import of Support Console` | single commit, fault not visible as a diff |
| Evaluation material removed | ✅ | ✅ (`evaluation-fixtures/`, `evaluation-tickets/`, README evaluation section) |
| Source repository modified? | No: `git status --porcelain` was identical before and after | No |
| Reusing an existing target directory | refused: `Target … already exists` | n/a |

Live API on the faulty copy (Org A): `status=open` → 7 tickets (3 pending + 4
resolved), `status=pending` → 9 (5 open + 4 resolved), `status=resolved` → 8
(5 open + 3 pending), no filter → 12. Org B results contained only Org B ticket
IDs (13–23).

## 9. Screenshots

Captured by Playwright (headless Chromium) with `make screenshots` against
isolated, freshly seeded servers, and saved to `docs/screenshots/`:
`01-login.png`, `02-organization-a-dashboard.png`,
`03-status-filter-pending.png`, `04-ticket-details.png`,
`05-organization-b-dashboard.png`.
