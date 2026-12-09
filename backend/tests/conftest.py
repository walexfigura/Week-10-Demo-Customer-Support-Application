"""Shared fixtures. Every test gets its own temporary SQLite database."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.configuration import Settings
from app.database import create_database_engine, create_session_factory, initialize_schema
from app.main import create_app
from app.models import Organization, User
from app.seed import DEMO_PASSWORD, ORGANIZATION_A, ORGANIZATION_B, seed_database

ORG_A_MANAGER = ORGANIZATION_A.users[0].email
ORG_A_AGENT = ORGANIZATION_A.users[1].email
ORG_B_MANAGER = ORGANIZATION_B.users[0].email
ORG_B_AGENT = ORGANIZATION_B.users[1].email


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        app_env="test",
        database_path=str(tmp_path / "test.sqlite3"),
        session_secret="test-secret",
        session_ttl_minutes=30,
    )


@pytest.fixture
def seeded_app(settings: Settings):  # type: ignore[no-untyped-def]
    app = create_app(settings)
    initialize_schema(app.state.engine)
    with app.state.session_factory() as db:
        seed_database(db)
    yield app
    app.state.engine.dispose()


@pytest.fixture
def client(seeded_app) -> Iterator[TestClient]:  # type: ignore[no-untyped-def]
    with TestClient(seeded_app) as test_client:
        yield test_client


@pytest.fixture
def db(seeded_app) -> Iterator[Session]:  # type: ignore[no-untyped-def]
    with seeded_app.state.session_factory() as session:
        yield session


@pytest.fixture
def empty_db(tmp_path: Path) -> Iterator[Session]:
    """An empty schema in a database separate from the seeded one."""
    engine = create_database_engine(f"sqlite:///{tmp_path / 'empty.sqlite3'}")
    initialize_schema(engine)
    with create_session_factory(engine)() as session:
        yield session
    engine.dispose()


def login(client: TestClient, email: str, password: str = DEMO_PASSWORD) -> dict[str, str]:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def org_a_manager(client: TestClient) -> dict[str, str]:
    return login(client, ORG_A_MANAGER)


@pytest.fixture
def org_a_agent(client: TestClient) -> dict[str, str]:
    return login(client, ORG_A_AGENT)


@pytest.fixture
def org_b_manager(client: TestClient) -> dict[str, str]:
    return login(client, ORG_B_MANAGER)


def organization_id(db: Session, name: str) -> int:
    return db.scalars(select(Organization.id).where(Organization.name == name)).one()


def user_by_email(db: Session, email: str) -> User:
    return db.scalars(select(User).where(User.email == email)).one()
