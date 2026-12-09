# Development guide

## Prerequisites

- Python 3.12+
- Node.js 20.12+ with npm 10+ (20.19+ or 22 LTS recommended)
- Optional: Docker with Compose v2

## First-time setup

```bash
scripts/setup.sh --with-browsers
```

This creates `backend/.venv` from the pinned `backend/requirements-dev.txt`,
runs `npm ci` against `frontend/package-lock.json`, and installs Playwright's
Chromium (only with `--with-browsers`; required for E2E tests).

## Database

The backend uses a single SQLite file (`DATABASE_PATH`). Commands (run in
`backend/`, or use the `make` targets from the root):

| Command | Make target | Effect |
| ------- | ----------- | ------ |
| `.venv/bin/python -m app.cli init-db` | `make db-init` | Create missing tables, no data |
| `.venv/bin/python -m app.cli seed` | `make db-seed` | Create tables and insert demo data (database must be empty) |
| `.venv/bin/python -m app.cli reset-db` | `make db-reset` | Delete the file, recreate and seed |
| `.venv/bin/python -m app.cli ensure-seeded` | — | Create tables and seed only if empty (used by Docker) |
| `.venv/bin/python -m app.cli show-config` | `make config` | Print effective settings (without secrets) |

Seed data (`backend/app/seed.py`) is deterministic: the same records, IDs and
timestamps are produced on every reset. Organization A has 12 tickets and
Organization B has 11, each covering all three statuses, with internal notes on
selected tickets.

## Running the application

```bash
make dev            # backend (auto-reload) + frontend in one terminal
# or
make dev-backend    # python -m app.cli serve --reload
make dev-frontend   # vite
```

The backend serves on `BACKEND_HOST:BACKEND_PORT`; the Vite server on
`FRONTEND_HOST:FRONTEND_PORT` proxies `/api` there. API docs: `http://127.0.0.1:<BACKEND_PORT>/docs`.

## Isolated environments (worktrees)

Each checkout keeps its own `.env`, database files, virtualenv and
`node_modules`, so several copies can run simultaneously.

```bash
git worktree add ../support-console-a
git worktree add ../support-console-b

cd ../support-console-a
scripts/setup.sh --with-browsers
scripts/configure-environment.sh                # derived ports, data/support-console-a.sqlite3
make db-reset && make dev

cd ../support-console-b
scripts/setup.sh --with-browsers
scripts/configure-environment.sh --backend-port 8201 --frontend-port 5301
make db-reset && make dev
```

`scripts/configure-environment.sh` writes:

- `BACKEND_PORT` / `FRONTEND_PORT` — derived from the checkout path unless given.
- `DATABASE_PATH=data/<name>.sqlite3` — separate development database.
- `SESSION_SECRET` — random per checkout.
- `E2E_BACKEND_PORT` / `E2E_FRONTEND_PORT` / `E2E_DATABASE_PATH` — separate E2E servers and database.
- `COMPOSE_PROJECT_NAME` and Docker host ports.

Use `--force` to overwrite an existing `.env`, `--name` to choose the label.

Without any `.env`, the defaults (8000/5173, `data/development.sqlite3`) are used.
One-off overrides also work: `BACKEND_PORT=8300 DATABASE_PATH=data/tmp.sqlite3 make dev-backend`.

## Docker Compose (optional)

```bash
docker compose up --build                                      # backend :8000, frontend :5173
COMPOSE_PROJECT_NAME=feature-x DOCKER_BACKEND_HOST_PORT=8101 \
  DOCKER_FRONTEND_HOST_PORT=5274 docker compose up --build     # a second isolated stack
docker compose --profile test run --rm backend-tests           # ruff + pytest in a container
docker compose --profile test run --rm frontend-tests          # eslint + tsc + vitest in a container
docker compose down -v                                         # stop and delete this project's volume
```

The backend container seeds its database volume on first start
(`ensure-seeded`). Each Compose project name gets its own named volume, network
and containers. Ports are bound to `127.0.0.1` only. No privileged containers or
Docker socket mounts are used.

## Code quality

```bash
make lint        # ruff check + ruff format --check + eslint
make typecheck   # tsc -b
make build       # tsc -b && vite build
make verify      # all of the above plus every test suite
```
