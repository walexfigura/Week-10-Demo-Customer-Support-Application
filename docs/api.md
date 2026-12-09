# API reference

Base path: `/api`. All request and response bodies are JSON. Interactive
OpenAPI docs are served by the backend at `/docs` (Swagger UI) and
`/openapi.json`.

## Authentication

Sign in to obtain a bearer token and send it on every other request:

```
Authorization: Bearer <access_token>
```

Tokens are opaque random strings backed by a server-side session that expires
after `SESSION_TTL_MINUTES` or on sign-out. The user's role and organization
are always loaded from the server; clients cannot supply them.

## Errors

| Status | Meaning | Body |
| ------ | ------- | ---- |
| 401 | Missing, invalid or expired token; invalid credentials | `{"detail": "..."}` + `WWW-Authenticate: Bearer` |
| 403 | Authenticated but role lacks the permission | `{"detail": "..."}` |
| 404 | Resource does not exist **or belongs to another organization** | `{"detail": "Ticket not found."}` |
| 422 | Validation error (bad field, unknown field, invalid status) | `{"detail": [ {"loc": [...], "msg": "..."} ]}` or `{"detail": "..."}` |

Request bodies reject unknown fields, so sending e.g. `organization_id`,
`role` or `author_id` returns 422.

## Endpoints

### `POST /api/auth/login`

Request: `{"email": "maya.manager@alder.example", "password": "SupportDemo!2026"}` (email is case-insensitive)

Response `200`:

```json
{
  "access_token": "…",
  "token_type": "bearer",
  "expires_at": "2026-12-09T23:00:00Z",
  "user": {
    "id": 1, "display_name": "Maya Chen", "email": "maya.manager@alder.example",
    "role": "support_manager", "organization": {"id": 1, "name": "Alder Labs"}
  }
}
```

`401` with `"Invalid email or password."` for unknown email or wrong password.

### `POST /api/auth/logout`

Revokes the current session. Response `204`.

### `GET /api/auth/me`

The current user (same shape as `user` above).

### `GET /api/users`

Users in the current user's organization (for assignment).
Response: `[{"id", "display_name", "email", "role"}]`.

### `GET /api/tickets`

Query parameters:

| Name | Values | Notes |
| ---- | ------ | ----- |
| `status` | `open`, `pending`, `resolved` | Optional. Omit for all statuses. Any other value → 422 |

Returns the organization's tickets, newest `created_at` first:

```json
[
  {
    "id": 12, "subject": "Data retention policy question", "status": "open",
    "customer_name": "Nora Lindqvist",
    "assigned_user": {"id": 2, "display_name": "Alex Rivera", "email": "alex.agent@alder.example", "role": "support_agent"},
    "created_at": "2026-10-01T09:00:00Z", "updated_at": "2026-10-01T09:00:00Z"
  }
]
```

### `GET /api/tickets/export`

Support managers only (`tickets:export`). Downloads the current user's
organization's tickets as CSV. The organization always comes from the session
user; any other query parameters are ignored.

Query parameters:

| Name | Values | Notes |
| ---- | ------ | ----- |
| `status` | `open`, `pending`, `resolved` | Optional. Omit for all statuses. Any other value → 422 |

Response `200`:

```
Content-Type: text/csv; charset=utf-8
Content-Disposition: attachment; filename="tickets-<open|pending|resolved|all>-<YYYYMMDD>.csv"
Cache-Control: no-store
```

The body is UTF-8 (no BOM) with CRLF line endings and standard CSV quoting. It has
one header row followed by one row per ticket, in the same order as
`GET /api/tickets` (newest `created_at` first, then highest `id`):

```
id,subject,status,created_at
12,Data retention policy question,open,2026-10-01T09:00:00Z
```

- `status` is the stored value; `created_at` matches the JSON API format (ISO 8601 UTC, `Z` suffix).
- Only these four columns are exported. Descriptions, customer details,
  assignees and internal notes are never included.
- Cells that start with `=`, `+`, `-`, `@`, a tab or a carriage return get a
  leading `'` so spreadsheet applications do not run them as formulas.
- If no tickets match, the body contains only the header row.

Errors: `401` for a missing, invalid or expired token; `403` (JSON, no CSV) for
users without `tickets:export`, such as support agents; `422` for an invalid `status`.

### `POST /api/tickets`

```json
{
  "subject": "Cannot download receipt",          // required, 1–200 chars (trimmed)
  "description": "The download button errors.",  // required, 1–5000 chars
  "customer_name": "Robin Test",                 // required, 1–120 chars
  "customer_email": "robin@customer.example",    // required, email format (stored lowercase)
  "status": "open",                              // optional, default "open"
  "assigned_user_id": 2                          // optional, must be in your organization
}
```

Response `201`: ticket detail. The ticket is always created in the current
user's organization.

### `GET /api/tickets/{ticket_id}`

Ticket detail = summary fields plus `organization_id`, `description`,
`customer_email`. `404` if missing or owned by another organization.

### `PATCH /api/tickets/{ticket_id}`

Partial update; send only the fields to change (at least one). Allowed fields:
`subject`, `description`, `customer_name`, `customer_email`, `status`,
`assigned_user_id` (`null` unassigns). Response `200`: ticket detail with a new
`updated_at`. `422` for invalid values, unknown fields (e.g. `organization_id`)
or a cross-organization assignee; `404` for other organizations' tickets.

### `GET /api/tickets/{ticket_id}/notes`

Internal notes, oldest first:
`[{"id", "ticket_id", "content", "author": {user summary}, "created_at"}]`.

### `POST /api/tickets/{ticket_id}/notes`

Request: `{"content": "Called the customer."}` (1–5000 chars, trimmed). The
author is the authenticated user. Response `201`: the note.

### `GET /api/health`

Unauthenticated liveness check: `{"status": "ok"}`.
