# Support Console

A small multi-organization customer support ticket application. Support staff
sign in, see only their own organization's tickets, filter them by status,
create and update tickets, change statuses and keep internal notes.

- **Frontend:** React 19, TypeScript, Vite, React Router
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2, SQLite
- **Tests:** pytest, Vitest + React Testing Library, Playwright
- **Quality:** Ruff, ESLint, TypeScript (`tsc`)

> **Local educational application.** Authentication uses salted scrypt password
> hashes and server-side sessions, but this is not a hardened production
> authentication system (no rate limiting, account lockout, password reset, MFA
> or audit logging). All organizations, people and tickets are fictional.

![Organization A ticket dashboard](docs/screenshots/02-organization-a-dashboard.png)

## Quick start

Requirements: Python 3.12+, Node.js 20.12+ with npm 10+ (Node 20.19+ or 22 LTS
recommended: on older 20.x npm prints a harmless engine warning for one lint
dependency), and a macOS/Linux shell. No
external services are needed.

```bash
scripts/setup.sh --with-browsers   # backend venv, npm ci, Playwright Chromium
make db-reset                      # create + seed backend/data/development.sqlite3
make dev                           # API on :8000, web app on :5173
```

Open http://127.0.0.1:5173 and sign in with a demo account below.

Prefer separate terminals? Run `make dev-backend` and `make dev-frontend`.
Run `make help` to list every command.

## Demo accounts

All accounts use the password **`SupportDemo!2026`** (local demonstration only).

| Organization                | Role            | Email                          |
| --------------------------- | --------------- | ------------------------------ |
| Alder Labs (Organization A) | Support Manager | `maya.manager@alder.example`   |
| Alder Labs (Organization A) | Support Agent   | `alex.agent@alder.example`     |
| Birch Outfitters (Organization B) | Support Manager | `morgan.manager@birch.example` |
| Birch Outfitters (Organization B) | Support Agent   | `avery.agent@birch.example`    |

## Common commands

| Task | Command |
| ---- | ------- |
| Install dependencies | `scripts/setup.sh --with-browsers` (or `make setup`) |
| Create a worktree-specific `.env` | `scripts/configure-environment.sh` (or `make env`) |
| Show effective backend config | `make config` |
| Create tables only | `make db-init` |
| Seed an empty database | `make db-seed` |
| Recreate + seed the database | `make db-reset` |
| Run both servers | `make dev` |
| Backend tests | `make test-backend` |
| Frontend unit tests | `make test-frontend` |
| End-to-end tests | `make test-e2e` |
| Lint (Ruff + ESLint) | `make lint` |
| Type check | `make typecheck` |
| Production build | `make build` |
| Everything | `make verify` |

## Running several isolated copies

Every worktree/checkout can run its own backend, frontend and database:

```bash
git worktree add ../support-console-feature-x
cd ../support-console-feature-x
scripts/setup.sh --with-browsers
scripts/configure-environment.sh      # writes .env with unique ports, DB file and secret
make db-reset && make dev
```

Ports, database location and secrets come from `.env` / environment variables;
nothing is hard-coded. Backend tests always use temporary databases, and E2E
tests start their own servers on separate ports with a dedicated database. See
[docs/development.md](docs/development.md) for details, including Docker Compose.

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Business rules](docs/business-rules.md)
- [Development & isolated environments](docs/development.md)
- [Environment variables](docs/environment-variables.md)
- [Testing](docs/testing.md)
- [Backend README](backend/README.md) · [Frontend README](frontend/README.md)

## Repository layout

```text
backend/            FastAPI application, seed data and pytest suite
frontend/           React application, Vitest tests and Playwright E2E tests
docs/               Architecture, API, rules, development guides, screenshots
scripts/            Setup, environment configuration, dev and verify scripts
docker-compose.yml  Optional containerized development/test environment
Makefile            Shortcuts for the commands above
```

## Known limitations

- Local educational authentication: no rate limiting, lockout, password reset,
  MFA, or audit trail. Session tokens are stored in `sessionStorage`.
- SQLite only; schema is created with `create_all` (no migration tool).
- Support Managers and Support Agents currently have identical permissions.
- Ticket lists are not paginated or searchable.
- Tickets cannot be deleted; notes cannot be edited or deleted.
- The frontend Docker image runs the Vite dev server (no production web server image).

<!-- evaluation-materials:start -->
## Evaluation materials

This repository is also used as a baseline for evaluating an AI software
engineering team. Engineering ticket descriptions live in `evaluation-tickets/`,
and controlled evaluation fixtures (including how to create disposable
evaluation copies) live in `evaluation-fixtures/`. See `ARTICLE_NOTES.md` and
`BASELINE_VERIFICATION.md`.
<!-- evaluation-materials:end -->
