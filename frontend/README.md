# Frontend

React 19 + TypeScript + Vite. See [../docs/architecture.md](../docs/architecture.md).

## Commands

```bash
npm ci                    # install locked dependencies
npm run dev               # dev server on FRONTEND_PORT, proxies /api to the backend
npm test                  # Vitest + React Testing Library
npm run lint              # ESLint
npm run typecheck         # tsc -b
npm run build             # production build into dist/
npx playwright install chromium
npm run test:e2e          # Playwright (starts isolated backend + frontend)
npm run screenshots       # regenerate ../docs/screenshots
```

Vite reads configuration from the repository-level `.env` (see
[../docs/environment-variables.md](../docs/environment-variables.md)).

## Layout

```text
src/
  api/          apiRequest client, typed endpoint modules, API types
  auth/         AuthProvider, useAuth/useCurrentUser, RequireAuth
  components/   reusable UI components
  pages/        route screens
  utils/        formatting, useAsync, ticket validation
  styles/       global.css (design tokens + styles)
  test/         test setup, fixtures, render helpers
e2e/            Playwright specs and screenshot capture
```
