# Backend guidelines

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

- Keep routes thin (`app/routes/*`); put logic in `app/services/*`. Routes depend on `require_permission(Permission.X)` and pass `organization_id=user.organization_id` into services.
- Reuse `ticket_service.get_organization_ticket` / `get_organization_tickets` for org-scoped access; `user_service.get_organization_user` for assignee checks.
- New permissions: add to `Permission` and `ROLE_PERMISSIONS` in `app/auth/authorization.py`.
- Raise domain errors from `app/errors.py` (NotFoundError, PermissionDeniedError, DomainValidationError); they are mapped to HTTP responses centrally.
- Pydantic schemas in `app/schemas/`; request models forbid extra fields.
- Timestamps via `utc_now()` and `UTCDateTime` column type.
- SQLAlchemy 2 typed `Mapped[...]` models; schema created via `Base.metadata.create_all` (no migrations).
- Ruff: line-length 110, py312, rules E,F,I,B,UP,N,S,SIM,RUF; `ruff format --check` enforced.
- Tests: pytest in `backend/tests/`, fresh temp SQLite per test via `conftest.py`.
