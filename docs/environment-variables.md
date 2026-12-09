# Environment variables

Configuration is read from real environment variables first, then from the
repository-level `.env` (shared by backend and frontend), then
`backend/.env`. Copy `.env.example` to `.env`, or run
`scripts/configure-environment.sh` to generate a worktree-specific one.

## Backend

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `APP_ENV` | `development` | `development`, `test` or `production`. `production` requires a non-default `SESSION_SECRET` and refuses `reset-db`. |
| `BACKEND_HOST` | `127.0.0.1` | Interface `python -m app.cli serve` binds to. |
| `BACKEND_PORT` | `8000` | Port for the API. |
| `DATABASE_PATH` | `data/development.sqlite3` | SQLite file. Relative paths resolve against `backend/`. |
| `SESSION_SECRET` | `local-development-secret-change-me` | Key used to HMAC session tokens before storing them. |
| `SESSION_TTL_MINUTES` | `480` | Session lifetime. |
| `CORS_ORIGINS` | *(empty)* | Comma-separated origins allowed to call the API directly. Not needed with the Vite proxy. |

## Frontend (Vite)

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `FRONTEND_HOST` | `127.0.0.1` | Interface for the Vite dev/preview server. |
| `FRONTEND_PORT` | `5173` | Vite dev/preview port (strict: fails if taken). |
| `VITE_API_BASE_URL` | `/api` | API base URL used by the browser. Set to e.g. `http://127.0.0.1:8000/api` to bypass the proxy (then set `CORS_ORIGINS`). |
| `API_PROXY_TARGET` | `http://BACKEND_HOST:BACKEND_PORT` | Where the Vite server proxies `/api`. |

## Tests

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `E2E_BACKEND_PORT` | `18000 + offset` | Backend port started by Playwright. The offset (0–999) is derived from the checkout path. |
| `E2E_FRONTEND_PORT` | `15000 + offset` | Frontend port started by Playwright. |
| `E2E_DATABASE_PATH` | `data/e2e.sqlite3` | Database recreated and seeded at the start of every E2E run. |
| `PYTHON` | `backend/.venv/bin/python` | Python interpreter Playwright uses to start the backend. |

Backend unit/API tests (pytest) do not use any of these: every test creates its
own temporary SQLite database.

## Docker Compose

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `COMPOSE_PROJECT_NAME` | `support-console` | Isolates containers, network and the `backend-data` volume. |
| `DOCKER_BACKEND_HOST_PORT` | `8000` | Host port mapped to the backend container. |
| `DOCKER_FRONTEND_HOST_PORT` | `5173` | Host port mapped to the frontend container. |
| `SESSION_SECRET` | development default | Passed to the backend container. |
