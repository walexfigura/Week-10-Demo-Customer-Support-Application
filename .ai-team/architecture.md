# Architecture

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

Technologies: Python 3.12, FastAPI 0.166, SQLAlchemy 2.1, Pydantic 2 / pydantic-settings, Uvicorn, SQLite, pytest, Ruff, TypeScript 5.9, React 19, React Router 7, Vite 6, Vitest 4 + React Testing Library + jsdom, Playwright, ESLint 9 (typescript-eslint), Docker Compose (optional), Make / bash scripts

# Architecture (verified against code)

Support Console: a multi-organization customer support ticket app.

```
Browser -> Vite dev server (FRONTEND_PORT) --/api proxy--> FastAPI (BACKEND_PORT) -> SQLite file
           React SPA                                       routes -> services -> models
```

## Backend (`backend/app`)
- Entry point: `app/main.py` `create_app(settings)` factory; CLI `app/cli.py` (`serve`, `init-db`, `seed`, `reset-db`, `ensure-seeded`, `show-config`).
- `configuration.py`: pydantic-settings `Settings` (env, root `.env`, `backend/.env`).
- `database.py`: engine (SQLite FKs on), `Base`, `UTCDateTime`, `utc_now`, `get_db`.
- `models/`: `Organization`, `User`, `Ticket`, `InternalNote`, `UserSession`, enums (`TicketStatus`, `UserRole`).
- `schemas/`: Pydantic request/response models (`auth`, `common`, `notes`, `tickets`, `users`); request models reject unknown fields.
- `routes/`: thin HTTP layer — `auth.py`, `users.py`, `tickets.py`, `notes.py`; all under `/api/...`.
- `services/`: business logic — `ticket_service.py` (`get_organization_tickets`, `get_organization_ticket`, `create_ticket`, `update_ticket`, `_validate_assignee`), `note_service.py`, `user_service.py` (`get_organization_user`).
- `auth/`: `passwords.py` (scrypt), `sessions.py` (HMAC-SHA256 token hash sessions), `authorization.py` (`Permission` StrEnum, `ROLE_PERMISSIONS`, `has_permission`, `ensure_permission`, `ensure_same_organization`).
- `dependencies/auth.py`: `get_current_user`, `CurrentUser`, `DatabaseSession`, `require_permission(Permission.X)`.
- `errors.py`: domain errors (`NotFoundError`, `PermissionDeniedError`, `DomainValidationError`, ...) mapped to HTTP codes.
- `seed.py`: deterministic demo data.

Request flow: route depends on `require_permission(...)` -> bearer token HMAC lookup of unexpired `UserSession` -> role check from DB -> service called with `organization_id=user.organization_id` -> every query filtered by organization -> domain errors converted to `{"detail": ...}`.

## Frontend (`frontend/src`)
- Entry: `main.tsx`, `App.tsx` (routes).
- `api/client.ts`: `apiRequest()` (base URL `VITE_API_BASE_URL`/`/api`, bearer token from sessionStorage, `ApiError` with `fieldErrors`, 401 handling via `onUnauthorized`).
- `api/auth.ts`, `api/tickets.ts` (`ticketsApi`, `usersApi`), `api/types.ts` (types, `TICKET_STATUSES`).
- `auth/`: `AuthContext.tsx` (AuthProvider), `useAuth.ts`, `RequireAuth.tsx`.
- `components/`: AppLayout, Button/ButtonLink, FormField, StatusFilter, StatusSelect, TicketTable, TicketForm, NotesPanel, Alert, LoadingState, EmptyState, PageHeader.
- `pages/`: LoginPage, TicketsPage, TicketDetailPage, NewTicketPage, EditTicketPage, NotFoundPage.
- `utils/`: `format.ts` (`formatStatus`, dates), `useAsync.ts`, `ticketValidation.ts`.
- `styles/global.css`: design tokens + component styles.

## Tests
- Backend: `backend/tests/` (conftest with temp SQLite per test).
- Frontend unit: colocated `*.test.ts(x)` in `src/api`, `src/components`, `src/pages`; helpers in `src/test/` (fixtures, render, setup).
- E2E: `frontend/e2e/*.spec.ts` (Playwright, own servers/DB).

## CI
Unknown — no CI configuration files present.

## Unknowns
- CI/CD pipeline: Unknown (no CI files present)
- Production deployment/hosting: Unknown (frontend Docker image runs Vite dev server only)
- Exact contents of frontend/index.html and eslint config file names not verified
- Purpose/content of evaluation-tickets/ and evaluation-fixtures/ not inspected (treated as untrusted evaluation material)
- Database migration strategy for existing data: Unknown (create_all only, no migration tool)
