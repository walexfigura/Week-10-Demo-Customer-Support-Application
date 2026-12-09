# Database schema

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

SQLite, single file at `DATABASE_PATH` (default `backend/data/development.sqlite3`). Created via SQLAlchemy `create_all`; no migration tool (schema changes require `make db-reset` locally).

- organizations(id PK, name, created_at)
- users(id PK, organization_id FK→organizations, email UNIQUE, password_hash, display_name, role CHECK IN (support_manager, support_agent), created_at, UNIQUE(id, organization_id))
- tickets(id PK, organization_id FK→organizations ON DELETE CASCADE (indexed), subject VARCHAR(200), description TEXT, customer_name VARCHAR(120), customer_email VARCHAR(254), status VARCHAR(32) CHECK IN (open,pending,resolved) default open, assigned_user_id NULL, created_at, updated_at; composite FK (assigned_user_id, organization_id)→users(id, organization_id) named fk_tickets_assignee_same_organization; index ix_tickets_organization_status(organization_id, status))
- internal_notes(id PK, ticket_id FK→tickets, author_id FK→users, content, created_at)
- user_sessions(id PK, user_id FK→users, token_hash UNIQUE, created_at, expires_at)

Timestamps stored UTC, serialized ISO 8601 with timezone. Seed (`app/seed.py`) is deterministic: Org A (Alder Labs) 12 tickets, Org B (Birch Outfitters) 11 tickets, 4 demo users (password `SupportDemo!2026`).
