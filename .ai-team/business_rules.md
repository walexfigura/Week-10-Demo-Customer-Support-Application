# Business rules

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

- Multi-tenant isolation: every user belongs to exactly one organization; tickets, notes and users are only visible/changeable within the user's organization. Services take `organization_id` from the authenticated user, never from the request.
- Cross-organization ticket access returns 404 "Ticket not found." (same as nonexistent) to avoid disclosure (`get_organization_ticket`, `ensure_same_organization`).
- New tickets are always created in the creator's organization; organization cannot be changed (unknown fields like `organization_id`, `role`, `author_id` → 422).
- Roles: `support_manager`, `support_agent`; currently identical permissions (`tickets:view`, `tickets:create`, `tickets:update`, `notes:view`, `notes:create`, `organization_users:view`) in `backend/app/auth/authorization.py`. Unknown roles get no permissions.
- Ticket statuses: `open`, `pending`, `resolved`; any transition allowed; default `open`. Invalid status filter → 422.
- Ticket fields: subject ≤200, description ≤5000, customer_name ≤120, customer_email valid (stored lowercase); trimmed.
- Assignee must be in the same organization (service check + composite FK `fk_tickets_assignee_same_organization`); `assigned_user_id: null` unassigns.
- `updated_at` refreshed on every update; PATCH requires at least one field.
- Ticket lists ordered by `created_at desc, id desc`; optional `status` filter; no pagination/search.
- Notes: author is signed-in user; content 1–5000 chars trimmed; oldest first; cannot be edited/deleted. Tickets cannot be deleted.
- Sessions: random token, only HMAC-SHA256 (SESSION_SECRET) stored; TTL `SESSION_TTL_MINUTES` (default 480); deleted on logout; identical error for wrong password/unknown email; email case-insensitive.
- `APP_ENV=production` requires non-default SESSION_SECRET and refuses `reset-db`.
