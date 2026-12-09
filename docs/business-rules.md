# Business rules

## Organizations and isolation

- Every user belongs to exactly one organization.
- Users can only see and change tickets, notes and users of their own organization.
- Requests for another organization's ticket (or its notes) respond **404 Not
  Found**, the same as a nonexistent ticket, so ticket IDs of other
  organizations are not disclosed.
- The organization of a new ticket is always the creator's organization. A
  ticket's organization can never be changed through the API.

## Roles and permissions

Roles are stored on the user record (`support_manager`, `support_agent`) and
mapped to permissions in `backend/app/auth/authorization.py`:

| Permission | Support Manager | Support Agent |
| ---------- | :-------------: | :-----------: |
| View tickets (`tickets:view`) | ✓ | ✓ |
| Create tickets (`tickets:create`) | ✓ | ✓ |
| Update tickets and statuses (`tickets:update`) | ✓ | ✓ |
| View internal notes (`notes:view`) | ✓ | ✓ |
| Create internal notes (`notes:create`) | ✓ | ✓ |
| View organization users (`organization_users:view`) | ✓ | ✓ |
| Export tickets as CSV (`tickets:export`) | ✓ | — |

The two roles share all standard ticket permissions. Exporting tickets is
manager-only: support agents (and any unknown role) get `403 Forbidden` from
`GET /api/tickets/export`.

## Ticket export

- Only support managers can export, and only their own organization's tickets.
  The organization comes from the signed-in user, never from the request.
- The optional `status` filter works the same way as on the ticket list. Without
  it, every ticket in the organization is exported.
- Columns: `id`, `subject`, `status`, `created_at` (ISO 8601 UTC), in ticket list
  order. Descriptions, customer details, assignees, internal notes and any
  user or session data are never exported.
- Cells that start with `=`, `+`, `-`, `@`, a tab or a carriage return are
  prefixed with `'` so spreadsheets do not run them as formulas.

## Tickets

- Statuses: `open`, `pending`, `resolved`. Any status may change to any other.
- New tickets default to `open`.
- Required fields: subject (≤200), description (≤5000), customer name (≤120),
  customer email (valid format). Leading/trailing whitespace is trimmed.
- A ticket may be unassigned or assigned to a user **in the same organization**
  (enforced by the service and by a composite foreign key in the database).
- `updated_at` changes whenever a ticket is updated.
- Ticket lists are ordered newest first by creation time.
- Status filtering: `status=open|pending|resolved` returns only tickets with
  that status; no filter returns all of the organization's tickets.

## Internal notes

- Notes are visible only to staff of the ticket's organization.
- The author is always the signed-in user.
- Content is required (≤5000 characters). Notes cannot be edited or deleted.

## Sessions

- Sign-in issues a random token; only its HMAC-SHA256 (keyed by
  `SESSION_SECRET`) is stored.
- Sessions expire after `SESSION_TTL_MINUTES` (default 480) and are deleted on sign-out.
- Wrong password and unknown email produce the same error message.
