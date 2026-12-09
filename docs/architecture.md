# Architecture

```text
Browser ──► Vite dev server (:FRONTEND_PORT) ──/api proxy──► FastAPI (:BACKEND_PORT) ──► SQLite file
            React SPA                                     routes → services → models
```

The browser talks to the API at `VITE_API_BASE_URL` (default `/api`). In
development the Vite server proxies `/api` to the backend, so the app is
same-origin and no CORS configuration is needed.

## Backend (`backend/app`)

| Path | Responsibility |
| ---- | -------------- |
| `main.py` | `create_app(settings)` factory: engine, session factory, error handlers, routers |
| `configuration.py` | `Settings` (pydantic-settings) read from env vars and `.env` |
| `database.py` | Engine creation (SQLite foreign keys on), `Base`, `UTCDateTime`, `get_db` dependency |
| `models/` | SQLAlchemy models: `Organization`, `User`, `Ticket`, `InternalNote`, `UserSession`, enums |
| `schemas/` | Pydantic request/response schemas. Request models reject unknown fields |
| `routes/` | Thin HTTP layer: `auth`, `users`, `tickets`, `notes` |
| `services/` | Business logic: `ticket_service`, `note_service`, `user_service` |
| `auth/passwords.py` | scrypt password hashing/verification |
| `auth/sessions.py` | Sign-in, server-side session creation, lookup and revocation |
| `auth/authorization.py` | Roles → permissions, `has_permission`, `ensure_permission`, `ensure_same_organization` |
| `dependencies/auth.py` | FastAPI dependencies: `get_current_user`, `CurrentUser`, `require_permission(...)` |
| `errors.py` | Domain errors (`NotFoundError`, `PermissionDeniedError`, …) mapped to HTTP status codes |
| `seed.py` | Deterministic fictional demonstration data |
| `cli.py` | `init-db`, `seed`, `reset-db`, `ensure-seeded`, `serve`, `show-config` |

### Request flow

1. A route declares `Depends(require_permission(Permission.X))`.
2. `get_authenticated_context` reads the `Authorization: Bearer <token>` header,
   HMACs the token with `SESSION_SECRET` and loads the matching unexpired
   `UserSession` → `User`.
3. `ensure_permission` checks the user's **role from the database** against
   `ROLE_PERMISSIONS`.
4. The route calls a service, passing `organization_id=user.organization_id`.
   Services filter every query by that organization.
5. Domain errors raised by services become JSON `{"detail": "..."}` responses.

### Reusable services

- **Ticket retrieval:** `app/services/ticket_service.py`
  - `get_organization_tickets(db, *, organization_id, status=None)` — the
    organization's tickets, newest first, optionally filtered by status. Used by
    `GET /api/tickets`.
  - `get_organization_ticket(db, *, organization_id, ticket_id)` — one ticket or
    `NotFoundError` (also for other organizations' tickets).
  - `create_ticket`, `update_ticket` — validate that assignees belong to the
    same organization.
- **Authorization:** `app/auth/authorization.py` (rules) and
  `app/dependencies/auth.py` (FastAPI integration).
- **Notes:** `app/services/note_service.py` — scoped through
  `get_organization_ticket`.

### Data model

```text
organizations (id, name, created_at)
users (id, organization_id → organizations, email UNIQUE, password_hash, display_name,
       role CHECK IN (support_manager, support_agent), created_at, UNIQUE(id, organization_id))
tickets (id, organization_id → organizations, subject, description, customer_name, customer_email,
         status CHECK IN (open, pending, resolved), assigned_user_id, created_at, updated_at,
         FOREIGN KEY (assigned_user_id, organization_id) → users(id, organization_id))
internal_notes (id, ticket_id → tickets, author_id → users, content, created_at)
user_sessions (id, user_id → users, token_hash UNIQUE, created_at, expires_at)
```

The composite foreign key on `tickets` makes the database itself reject an
assignee from another organization, in addition to the service-level check.
Timestamps are stored as UTC and returned as ISO 8601 with a timezone.

## Frontend (`frontend/src`)

| Path | Responsibility |
| ---- | -------------- |
| `api/client.ts` | `apiRequest()` — base URL, bearer token, JSON, `ApiError` normalization, 401 handling |
| `api/auth.ts`, `api/tickets.ts` | Typed endpoint functions (`authApi`, `ticketsApi`, `usersApi`) |
| `api/types.ts` | Types mirroring the API schemas, `TICKET_STATUSES` |
| `auth/` | `AuthProvider` (session state), `useAuth`/`useCurrentUser`, `RequireAuth` route guard |
| `components/` | Reusable UI: `AppLayout`, `Button`/`ButtonLink`, `FormField`, `StatusFilter`, `StatusSelect`, `TicketTable`, `TicketForm`, `NotesPanel`, `Alert`, `LoadingState`, `EmptyState`, `PageHeader` |
| `pages/` | Route screens: login, ticket list, details, new, edit |
| `utils/` | `format.ts` (labels/dates), `useAsync.ts` (abortable loading state), `ticketValidation.ts` |
| `styles/global.css` | Design tokens (CSS variables) and component styles |

Conventions:

- Pages fetch data with `useAsync` and render `LoadingState` / `Alert` / `EmptyState`.
- All HTTP goes through `apiRequest`; components never call `fetch` directly.
- The ticket list keeps its status filter in the URL (`/tickets?status=pending`).
- Status labels come from `formatStatus()`; statuses are currently shown as plain text.
- Forms use `FormField` for accessible labels and errors, validate on the client and
  also display server-side validation errors (`ApiError.fieldErrors`).
