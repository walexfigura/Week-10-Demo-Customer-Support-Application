# Security guidelines

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

Support Console: a FastAPI/SQLAlchemy/SQLite backend with a React SPA, serving several organizations from one database. Security-relevant facts checked in the code:

AUTHENTICATION
- Users sign in at POST /api/auth/login. Passwords are hashed with salted scrypt (app/auth/passwords.py). When the email is unknown, the code still checks the password against DUMMY_PASSWORD_HASH so both failures take similar time, and wrong password and unknown email return the same message, "Invalid email or password." Keep both behaviours.
- Sessions use an opaque token from secrets.token_urlsafe(32). The server stores only HMAC-SHA256(token, SESSION_SECRET) in user_sessions.token_hash (app/auth/sessions.py). Never store, log or return raw tokens or password hashes. Every check must enforce expiry (expires_at <= utc_now() → 401). Logout deletes the session row.
- All protected routes must depend on require_permission(Permission.X) or CurrentUser from app/dependencies/auth.py. The only intended unauthenticated endpoints are /api/health and /api/auth/login. Every new route needs a test in the unauthorized-access style: no token, forged token and expired session must each return 401 with WWW-Authenticate: Bearer.

AUTHORIZATION / ROLES
- Roles come from the database (User.role) and map to permissions through ROLE_PERMISSIONS in app/auth/authorization.py. Request bodies must never accept role, organization_id, author_id or user_id. Request schemas extend RequestModel, which rejects unknown fields; keep that, and make sure new request schemas inherit from it. support_manager and support_agent currently have the same permissions. Any role-specific feature must add a new Permission, map it explicitly, and include negative tests showing the role without it gets 403.

DATA ISOLATION (highest-risk area)
- Every service query must filter by the authenticated user's organization_id (current_user.organization_id), never by an ID taken from the request. Look up tickets through ticket_service.get_organization_ticket. Notes, and any future child resources such as attachments or exports, must reach their data through the organization-scoped parent ticket.
- Another organization's resources must return 404, exactly like a missing ID, so their existence isn't revealed. Writes must not change anything: assert the database state is unchanged after a denied request.
- Assignees and any user references must belong to the same organization. This is checked in the service and backed by the composite foreign key (assigned_user_id, organization_id). Don't remove either.
- New list, search, filter, export or aggregate endpoints (counts, dashboards, CSV) must be scoped by organization and tested with data from both Org A and Org B present.

SENSITIVE DATA
- Response schemas (ResponseModel) are allow-lists. Never include password_hash, token_hash or session data. customer_email and description appear only in TicketDetail. Exports must explicitly exclude restricted fields; test this.
- Settings.show-config must not print SESSION_SECRET.

INJECTION / INPUT
- Use SQLAlchemy expressions only. No raw SQL, text() with string formatting, or f-string queries. Ruff's S rules (bandit) are enabled and must stay enabled; don't add `# noqa: S...` without a justification. Validate enums and query parameters with typed FastAPI/Pydantic models; invalid values return 422. If CSV exports are added, defend against formula injection (cells starting with =, +, -, @).
- Frontend: render user content through React's normal escaping. dangerouslySetInnerHTML is not allowed. All HTTP calls go through apiRequest.

SECRETS / CONFIGURATION
- SESSION_SECRET comes from env/.env. The production validator rejects the default secret; keep it. .env and .env.* are gitignored. Never commit real secrets. Test fixtures use "test-secret".
- CORS is off by default. CORSMiddleware is added only with an explicit origin list and must never be set to "*" with credentials. Servers bind to 127.0.0.1 by default.
- Known accepted limitations (don't report as new findings unless a change makes them worse): no rate limiting or lockout, no MFA, tokens kept in sessionStorage, no audit log.

DEPENDENCIES
- Dependencies are fully pinned in backend/requirements*.txt and frontend/package-lock.json. Any new or changed dependency needs justification. Watch for typosquatted names: requirements-dev.txt pins `httpx2` / `httpcore2` rather than the well-known `httpx`/`httpcore`, and their provenance should be confirmed.

INDEPENDENT SECURITY TESTS
- Put them under backend/tests/security/ (include an __init__.py), using pytest. Reuse the fixtures in backend/tests/conftest.py (client, db, org_a_manager, org_a_agent, org_b_manager, the login() helper and the user_by_email/organization_id helpers). Each test gets its own temporary SQLite database, so no external services are needed.
- Required patterns: 401 on every new endpoint without, with forged, and with expired tokens; Org A vs Org B IDOR tests on read, update, list and child resources (404 response, no state change); mass-assignment attempts (organization_id, role, author_id, id) return 422; restricted fields are absent from responses and exports; 403 for any role-gated permission.
