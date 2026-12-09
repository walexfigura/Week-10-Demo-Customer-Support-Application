# Testing strategy

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

1. Backend API and service behaviour is the main layer. Use pytest through the in-process FastAPI TestClient against the seeded temporary database. Cover auth (401), organization isolation (404 across organizations), role and permission checks, validation (422), status filtering, ticket create/update and notes. This layer is fast and needs no network, so it is the most reliable in the sandbox.
2. Frontend component behaviour comes next. Use Vitest + RTL with the API modules mocked. Cover rendering, the URL-driven status filter, forms and validation messages, and error/retry states.
3. Run regression checks with the existing suites: backend pytest (104 baseline tests) and frontend vitest (28 baseline tests in 6 files). Also run the static gates: ruff check, ruff format --check, eslint, tsc and the vite build.
4. Treat Playwright E2E (6 baseline tests) as optional, environment-dependent evidence. It needs Chromium, which needs network access to install.
5. For security-sensitive changes (auth/, dependencies/auth.py, routes/auth.py), always rerun test_cross_organization.py, test_unauthorized_access.py, test_authorization.py and test_auth.py.
6. For bug fixes, write a QA test that reproduces the documented wrong behaviour so it fails before the fix. For example, the filtering-regression fixture flips `Ticket.status == status` to `!=` and makes 13 backend filtering tests fail.
