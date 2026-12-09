# Frontend guidelines

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

- React 19 function components + TypeScript (strict tsc -b), React Router 7.
- All HTTP through `apiRequest` in `src/api/client.ts`; add typed endpoint functions to `src/api/*.ts` and mirror backend schemas in `src/api/types.ts`. Components never call `fetch` directly.
- Pages load data with `useAsync` and render `LoadingState` / `Alert` / `EmptyState`.
- Ticket list status filter lives in the URL (`/tickets?status=pending`).
- Status labels via `formatStatus()` (`utils/format.ts`); status options from `TICKET_STATUSES`.
- Forms use `FormField` for accessible labels/errors, client-side validation (`utils/ticketValidation.ts`) and display server `ApiError.fieldErrors`.
- Styling: plain CSS in `src/styles/global.css` with CSS variable design tokens (no CSS framework).
- Tests: Vitest + RTL colocated `*.test.tsx`, API mocked with `vi.spyOn`; use `src/test/render.tsx` and `src/test/fixtures.ts`. E2E in `frontend/e2e/`.
- Lint: ESLint 9 with react-hooks and react-refresh plugins.
