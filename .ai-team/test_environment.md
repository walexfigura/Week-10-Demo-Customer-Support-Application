# Test environment

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

Container with Python 3.12, Node 20 and git, with no host dependencies. The backend uses a virtualenv at backend/.venv installed from the pinned backend/requirements-dev.txt (FastAPI 0.166, SQLAlchemy 2.1, pytest 9.2, ruff 0.17.6). The frontend uses node_modules installed with `npm ci` from frontend/package-lock.json (Vitest 4.1, TypeScript 5.9, ESLint 9, Vite 6, Playwright 1.65).

No database server or other external service is needed. SQLite is file-based, and pytest creates a temporary database per test. Vitest runs in jsdom with VITE_API_BASE_URL=/api. Playwright E2E also needs Chromium, installed separately with `npx playwright install chromium` (network), and starts its own servers on ports derived from the checkout path (18000+ and 15000+).

On Node versions below 20.19, `npm ci` prints a harmless EBADENGINE warning for eslint-visitor-keys. No .env is required, since tests use built-in defaults.

## Execution environment

Isolation: `docker`. Services: none declared.
