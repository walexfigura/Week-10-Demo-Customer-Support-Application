# Testing

| Suite | Location | Command | Isolation |
| ----- | -------- | ------- | --------- |
| Backend API & services | `backend/tests/` | `make test-backend` (`cd backend && .venv/bin/python -m pytest`) | Fresh temporary SQLite database per test (`tmp_path`) |
| Frontend components | `frontend/src/**/*.test.tsx` | `make test-frontend` (`cd frontend && npm test`) | jsdom; API modules mocked with `vi.spyOn` |
| End-to-end | `frontend/e2e/*.spec.ts` | `make test-e2e` (`cd frontend && npx playwright test`) | Playwright starts its own backend + Vite server on E2E ports with a freshly reset `E2E_DATABASE_PATH` |

## Backend coverage

- `test_auth.py` — valid/invalid sign-in, case-insensitive email, unknown fields rejected, `/me`, sign-out revokes the session, password hashing.
- `test_unauthorized_access.py` — every protected endpoint returns 401 without a token, with a forged token, and with an expired session.
- `test_ticket_service.py` — the reusable `get_organization_tickets` service: no filter, each status, organization isolation for every filter, empty results, single-ticket lookup.
- `test_tickets_api.py` — listing, Open/Pending/Resolved filtering, invalid status values, creation and validation, status updates, field updates and unassignment, rejected organization changes, cross-organization assignees.
- `test_cross_organization.py` — reading, updating, listing notes and adding notes on another organization's tickets is denied (404) and has no effect.
- `test_notes_api.py` — listing and creating notes, author from session, validation.
- `test_authorization.py` — permission mapping, unknown roles, organization guard, database-level constraints.
- `test_seed.py`, `test_cli.py` — deterministic seed, reset/ensure-seeded commands, production safeguards.

## Frontend coverage

- `TicketTable.test.tsx` — columns and row rendering.
- `TicketsPage.test.tsx` — loading, empty and filtered-empty states, status filtering (API calls and URL), API error + retry.
- `TicketForm.test.tsx` — client validation, submission payload, server validation errors.
- `TicketDetailPage.test.tsx` — details rendering, status update success/failure, load errors, adding notes.
- `client.test.ts` — auth header, query strings, error normalization, network errors, 401 handling.
- `LoginPage.test.tsx` — demo account reference, validation, invalid credentials, redirect.

## End-to-end coverage

- `support-console.spec.ts` — Org A sign-in, Org A-only tickets, filtering by each status, ticket creation, status update, note creation, ticket details, sign-out; Org B sees only Org B tickets; invalid credentials.
- `api-authorization.spec.ts` — Org B cannot read/update Org A tickets or notes via the API; organization cannot be changed; unauthenticated requests rejected.

## Screenshots

`make screenshots` reruns `frontend/e2e/screenshots.capture.ts` against
isolated servers and rewrites `docs/screenshots/*.png`.
