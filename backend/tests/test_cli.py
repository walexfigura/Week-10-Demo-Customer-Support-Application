from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app import cli
from app.configuration import get_settings
from app.database import create_database_engine, create_session_factory
from app.models import Ticket


@pytest.fixture
def cli_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    database_path = tmp_path / "nested" / "cli.sqlite3"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_PATH", str(database_path))
    get_settings.cache_clear()
    yield database_path
    get_settings.cache_clear()


def _ticket_count(database_path: Path) -> int:
    engine = create_database_engine(f"sqlite:///{database_path}")
    with create_session_factory(engine)() as db:
        count = db.scalar(select(func.count()).select_from(Ticket)) or 0
    engine.dispose()
    return count


def test_reset_db_creates_and_seeds_a_fresh_database(cli_database: Path) -> None:
    cli.reset_db()
    seeded = _ticket_count(cli_database)
    assert seeded > 0

    cli.reset_db()
    assert _ticket_count(cli_database) == seeded


def test_ensure_seeded_is_idempotent(cli_database: Path) -> None:
    cli.ensure_seeded()
    first = _ticket_count(cli_database)
    cli.ensure_seeded()
    assert _ticket_count(cli_database) == first > 0


def test_reset_db_refuses_production(cli_database: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SESSION_SECRET", "a-real-secret")
    get_settings.cache_clear()
    with pytest.raises(SystemExit):
        cli.reset_db()


def test_production_requires_a_session_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.configuration import Settings

    with pytest.raises(ValueError, match="SESSION_SECRET"):
        Settings(_env_file=None, app_env="production")  # type: ignore[call-arg]
