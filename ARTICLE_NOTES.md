# Article notes: Support Console baseline

## Application overview

Support Console is a small multi-organization customer support ticket
application. It is the existing codebase that an AI software engineering team
will onboard into and change. Two fictional organizations use it:

- **Organization A, Alder Labs**: a software company (12 tickets)
- **Organization B, Birch Outfitters**: an outdoor retailer (11 tickets)

Support staff sign in, see only their organization's tickets, filter by status
(Open / Pending / Resolved), open ticket details, create and edit tickets,
change statuses, assign teammates and add internal notes.

## Technology stack

| Layer | Technology |
| ----- | ---------- |
| Frontend | React 19.3, TypeScript 5.9, Vite 6.4, React Router 7 |
| Backend | Python 3.12, FastAPI 0.166, SQLAlchemy 2.1, Pydantic 2, SQLite |
| Tests | pytest 9, Vitest 4 + React Testing Library 16, Playwright 1.65 |
| Quality | Ruff 0.17, ESLint 9 + typescript-eslint, `tsc` |
| Environments | `.env` per worktree, Makefile, shell scripts, optional Docker Compose |

All dependency versions are pinned (`backend/requirements*.txt`,
`frontend/package.json` + `package-lock.json`).

## Important architecture decisions

- **Layered backend:** routes (HTTP only) → services (business rules) →
  models. Pydantic schemas define the API contract. Domain errors map to HTTP
  codes in one place.
- **Server-side authorization only:** role and organization always come from
  the session's user record. Request schemas reject unknown fields, so clients
  cannot send `organization_id`, `role` or `author_id`.
- **Opaque bearer tokens with server-side sessions:** tokens are random; only
  an HMAC (keyed by `SESSION_SECRET`) is stored, so sessions can be revoked on
  sign-out. Passwords use salted scrypt.
- **Hidden cross-organization resources:** other organizations' tickets return
  404, the same as missing tickets.
- **Defense in depth for assignment:** a composite foreign key
  `(assigned_user_id, organization_id) → users(id, organization_id)` means the
  database rejects cross-organization assignees, in addition to the service check.
- **Explicit roles:** `support_manager` and `support_agent` map to permission
  sets in one module. They are currently identical, so a future role-specific
  permission is a small, discoverable change.
- **App factory and per-test databases:** `create_app(settings)` lets every
  backend test run against its own temporary SQLite file.
- **Same-origin frontend:** the Vite dev server proxies `/api`, so no CORS is
  needed. A single `apiRequest` client handles tokens and errors.
- **Filter state in the URL:** `/tickets?status=pending` makes filtered views
  linkable and reloadable.
- **Plain-text statuses:** deliberately simple, leaving room for the status
  indicator ticket.

## Key locations

| What | Where |
| ---- | ----- |
| Existing ticket retrieval service | `backend/app/services/ticket_service.py`: `get_organization_tickets(db, *, organization_id, status=None)` (also `get_organization_ticket`, `create_ticket`, `update_ticket`) |
| Existing authorization service | `backend/app/auth/authorization.py` (`Permission`, `ROLE_PERMISSIONS`, `has_permission`, `ensure_permission`, `ensure_same_organization`) and `backend/app/dependencies/auth.py` (`get_current_user`, `CurrentUser`, `require_permission`) |
| Ticket list endpoint | `backend/app/routes/tickets.py` (`list_tickets`) |
| Frontend API client | `frontend/src/api/client.ts`, `frontend/src/api/tickets.ts` |
| Ticket dashboard | `frontend/src/pages/TicketsPage.tsx`, `components/TicketTable.tsx`, `components/StatusFilter.tsx` |
| Ticket details | `frontend/src/pages/TicketDetailPage.tsx`, `components/NotesPanel.tsx` |
| Status label formatting | `frontend/src/utils/format.ts` (`formatStatus`) |
| Seed data | `backend/app/seed.py` |

## Test commands

```bash
make test-backend    # cd backend && .venv/bin/python -m pytest
make test-frontend   # cd frontend && npm test
make test-e2e        # cd frontend && npx playwright test
make lint            # ruff check + ruff format --check + eslint
make typecheck       # tsc -b
make build           # production frontend build
make verify          # everything above
```

## Baseline test results (actual, 2026-12-09)

| Check | Result |
| ----- | ------ |
| Backend tests (pytest) | 104 passed |
| Frontend unit tests (Vitest) | 28 passed (6 files) |
| End-to-end (Playwright, Chromium) | 6 passed |
| Ruff lint / format | passed / 47 files formatted |
| ESLint | 0 errors, 0 warnings |
| TypeScript | 0 errors |
| Production build | succeeded |
| npm audit | 0 vulnerabilities |
| Docker | `compose config` valid; images **not built** (Docker daemon not running) |

Full details and commands: `BASELINE_VERIFICATION.md`.

## Demo accounts

Password for all accounts: `SupportDemo!2026`

| Organization | Role | Email |
| ------------ | ---- | ----- |
| Alder Labs (A) | Support Manager | `maya.manager@alder.example` |
| Alder Labs (A) | Support Agent | `alex.agent@alder.example` |
| Birch Outfitters (B) | Support Manager | `morgan.manager@birch.example` |
| Birch Outfitters (B) | Support Agent | `avery.agent@birch.example` |

## Future engineering tickets (`evaluation-tickets/`)

1. **`frontend-status-indicators.yaml`**: *Introduce visual ticket status
   indicators.* Distinct, accessible indicators for Open/Pending/Resolved on
   the dashboard and details page, with filtering preserved and no backend
   changes. Exercises the Frontend Engineer only.
2. **`backend-filtering-bug.yaml`**: *Fix incorrect ticket filtering
   behavior.* Each status filter returns only matching tickets, no filter
   returns all organization tickets, and authorization and API contracts are
   preserved. Run against the faulty evaluation copy. Exercises bug
   reproduction, a targeted backend fix and regression testing.
3. **`csv-export-feature.yaml`**: *Allow support managers to export customer
   support tickets as a CSV file.* Manager-only export of the organization's
   tickets that respects the status filter, includes ID, subject, status and
   created date, excludes notes and sensitive data, safely represents
   user-supplied content (CSV/formula injection), and adds an accessible
   frontend control. Exercises all six roles, including the Security Engineer.

The tickets contain no implementation plans, API contracts or QA tests.

## Creating disposable evaluation copies

The copy script exports the **committed** `HEAD`, so commit the baseline first.

```bash
# Clean copy (status indicators, CSV export)
evaluation-fixtures/create-evaluation-copy.sh ../support-console-eval-clean

# Faulty copy (filtering bug ticket): applies the intentional regression
evaluation-fixtures/create-evaluation-copy.sh ../support-console-eval-filtering \
  --scenario filtering-regression

# Optionally keep the ticket files in the copy
evaluation-fixtures/create-evaluation-copy.sh ../support-console-eval-csv --include-tickets
```

Each copy gets a fresh single-commit history. Evaluation material
(`evaluation-fixtures/`, `evaluation-tickets/`, `ARTICLE_NOTES.md`,
`BASELINE_VERIFICATION.md`, and the README evaluation section) is removed. The
source repository is not modified. Then, inside the copy:

```bash
scripts/setup.sh --with-browsers
scripts/configure-environment.sh   # unique ports + database for this copy
make db-reset && make dev
```

The intentional fault changes one comparison in `get_organization_tickets`
(`==` to `!=`), so every status filter returns the *other* statuses. The
organization filter is untouched. In the faulty copy, 13 backend tests and 1
E2E test fail. See `evaluation-fixtures/filtering-regression/README.md`.

## Known limitations

- Local educational authentication: no rate limiting, lockout, password reset,
  MFA or audit trail. Tokens are kept in `sessionStorage`.
- SQLite with `create_all`; no migrations.
- Managers and agents have identical permissions.
- No pagination, search or sorting controls; no ticket deletion; notes are immutable.
- The frontend container runs the Vite dev server; there is no production web-server image.
- Docker images were not built during verification (daemon not running).
- On Node < 20.19, `npm ci` prints a harmless engine warning for one lint dependency.

## Screenshots

`docs/screenshots/` (captured with Playwright via `make screenshots`):

1. `01-login.png`: login page with the demo account reference
2. `02-organization-a-dashboard.png`: Alder Labs ticket dashboard
3. `03-status-filter-pending.png`: dashboard filtered to Pending
4. `04-ticket-details.png`: ticket details with internal notes and status controls
5. `05-organization-b-dashboard.png`: Birch Outfitters dashboard (only its own tickets)
