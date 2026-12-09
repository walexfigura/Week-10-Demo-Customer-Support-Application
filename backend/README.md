# Backend

FastAPI + SQLAlchemy 2 + SQLite. See [../docs/architecture.md](../docs/architecture.md)
and [../docs/api.md](../docs/api.md).

## Setup

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # requirements.txt = runtime only
```

## Commands

```bash
.venv/bin/python -m app.cli reset-db       # recreate + seed DATABASE_PATH
.venv/bin/python -m app.cli serve --reload # run on BACKEND_HOST:BACKEND_PORT
.venv/bin/python -m pytest                 # tests (temporary databases)
.venv/bin/python -m ruff check . && .venv/bin/python -m ruff format --check .
```

Other CLI commands: `init-db`, `seed`, `ensure-seeded`, `show-config`.

## Layout

```text
app/
  main.py            create_app() factory
  configuration.py   Settings from env / .env
  database.py        engine, Base, UTCDateTime, get_db
  errors.py          domain errors → HTTP status codes
  models/            Organization, User, Ticket, InternalNote, UserSession, enums
  schemas/           request/response models
  routes/            auth, users, tickets, notes
  services/          ticket_service, note_service, user_service
  auth/              passwords, sessions, authorization
  dependencies/      get_current_user, require_permission
  seed.py            deterministic demo data
  cli.py             management commands
tests/               pytest suite
```
