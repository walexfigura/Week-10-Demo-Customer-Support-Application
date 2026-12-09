"""Command-line entry points: ``python -m app.cli <command>``.

Commands:
  init-db   Create tables in the configured database if they do not exist.
  seed      Insert demonstration data into an empty database.
  reset-db  Delete and recreate the configured database, then seed it.
  ensure-seeded  Create tables and seed only if the database is empty (used by Docker).
  serve     Run the API with uvicorn using BACKEND_HOST and BACKEND_PORT.
  show-config  Print the effective (non-secret) configuration.
"""

import argparse
import sys

from app.configuration import get_settings
from app.database import create_database_engine, create_session_factory, initialize_schema
from app.seed import database_has_data, seed_database


def _engine():  # type: ignore[no-untyped-def]
    settings = get_settings()
    settings.resolved_database_path.parent.mkdir(parents=True, exist_ok=True)
    return create_database_engine(settings.database_url)


def init_db() -> None:
    initialize_schema(_engine())
    print(f"Initialized database at {get_settings().resolved_database_path}")


def seed() -> None:
    engine = _engine()
    initialize_schema(engine)
    with create_session_factory(engine)() as db:
        if database_has_data(db):
            sys.exit("Database already contains data. Use `python -m app.cli reset-db` to recreate it.")
        seed_database(db)
    print(f"Seeded demonstration data into {get_settings().resolved_database_path}")


def reset_db() -> None:
    settings = get_settings()
    path = settings.resolved_database_path
    if settings.app_env == "production":
        sys.exit("Refusing to reset a production database.")
    for suffix in ("", "-wal", "-shm", "-journal"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)
    seed()


def ensure_seeded() -> None:
    engine = _engine()
    initialize_schema(engine)
    with create_session_factory(engine)() as db:
        if database_has_data(db):
            print("Database already contains data; skipping seed.")
            return
        seed_database(db)
    print(f"Seeded demonstration data into {get_settings().resolved_database_path}")


def serve() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:create_app",
        factory=True,
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.app_env == "development" and "--reload" in sys.argv,
    )


def show_config() -> None:
    settings = get_settings()
    print(f"APP_ENV={settings.app_env}")
    print(f"BACKEND_HOST={settings.backend_host}")
    print(f"BACKEND_PORT={settings.backend_port}")
    print(f"DATABASE_PATH={settings.resolved_database_path}")
    print(f"CORS_ORIGINS={settings.cors_origins}")
    print(f"SESSION_TTL_MINUTES={settings.session_ttl_minutes}")


COMMANDS = {
    "init-db": init_db,
    "seed": seed,
    "reset-db": reset_db,
    "ensure-seeded": ensure_seeded,
    "serve": serve,
    "show-config": show_config,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    parser.add_argument("command", choices=sorted(COMMANDS))
    parser.add_argument("--reload", action="store_true", help="Auto-reload (serve, development only)")
    args = parser.parse_args()
    COMMANDS[args.command]()


if __name__ == "__main__":
    main()
