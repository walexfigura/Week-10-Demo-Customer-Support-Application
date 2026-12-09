# Testing guidelines

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

Backend (pytest 9, FastAPI TestClient, SQLAlchemy/SQLite):
- Put independent QA tests in backend/tests/qa/ as test_*.py files, and add an empty backend/tests/qa/__init__.py. backend/tests is a package because it has an __init__.py, so the subpackage keeps module names unique and still picks up the fixtures in backend/tests/conftest.py: settings, seeded_app, client, db, empty_db, org_a_manager, org_a_agent and org_b_manager. You can also import helpers with `from tests.conftest import login, organization_id, user_by_email, ORG_A_MANAGER, ORG_B_MANAGER`.
- Every test gets its own temporary SQLite database (tmp_path). No external database or service is needed, and you should never point tests at backend/data/*.sqlite3.
- Take expected values from the docs: docs/business-rules.md, docs/api.md and the seed facts in BASELINE_VERIFICATION.md. Org A (Alder Labs) has 12 tickets: 5 open, 3 pending, 4 resolved. Org B (Birch Outfitters) has 11 tickets: 5 open, 3 pending, 3 resolved, with IDs 13–23. A ticket from another organization returns 404, not 403. Unknown body fields return 422. An invalid status filter returns 422. A missing or invalid token returns 401.
- Ruff applies to tests too (line length 110; rules E, F, I, B, UP, N, S, SIM, RUF; tests/** may ignore S105/S106). Keep QA tests lint-clean, because `ruff check .` and `ruff format --check .` run over the whole backend.

Frontend (Vitest 4 + jsdom + React Testing Library + user-event + jest-dom):
- Put QA tests in frontend/src/qa/ as *.test.ts or *.test.tsx. vite.config.ts only includes src/**/*.test.{ts,tsx}, and the setup file is src/test/setup.ts. restoreMocks is true. Use the helpers in src/test/render.tsx and src/test/fixtures.ts. Mock the API modules with vi.spyOn on authApi, ticketsApi and usersApi, following the convention in docs/testing.md. Never call fetch directly.
- These files are type-checked by tsc (tsconfig.app.json includes src with strict, noUnusedLocals and noUncheckedIndexedAccess) and linted by ESLint, so they must compile cleanly or `npm run typecheck`, `npm run lint` and `npm run build` will fail.

E2E (Playwright, frontend/e2e/*.spec.ts): this suite needs Chromium (`npx playwright install chromium`, which downloads from the network). It starts its own backend and Vite servers on E2E ports with a freshly reset database. Don't use it for independent QA in the sandbox unless browsers are available.

Never change application code. When reporting results, separate assertion failures from environment errors such as a missing venv, node_modules or browsers.
