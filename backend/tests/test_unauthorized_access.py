import pytest
from fastapi.testclient import TestClient

PROTECTED_ENDPOINTS = [
    ("GET", "/api/auth/me"),
    ("GET", "/api/users"),
    ("GET", "/api/tickets"),
    ("GET", "/api/tickets/export"),
    ("POST", "/api/tickets"),
    ("GET", "/api/tickets/1"),
    ("PATCH", "/api/tickets/1"),
    ("GET", "/api/tickets/1/notes"),
    ("POST", "/api/tickets/1/notes"),
]


@pytest.mark.parametrize(("method", "path"), PROTECTED_ENDPOINTS)
def test_endpoints_require_authentication(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(("method", "path"), PROTECTED_ENDPOINTS)
def test_endpoints_reject_invalid_tokens(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={}, headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_expired_session_is_rejected(client: TestClient, seeded_app) -> None:  # type: ignore[no-untyped-def]
    from datetime import timedelta

    from app.database import utc_now
    from app.models import UserSession
    from tests.conftest import ORG_A_MANAGER, login

    headers = login(client, ORG_A_MANAGER)
    with seeded_app.state.session_factory() as db:
        for session in db.query(UserSession).all():
            session.expires_at = utc_now() - timedelta(minutes=1)
        db.commit()
    assert client.get("/api/tickets", headers=headers).status_code == 401


def test_expired_session_is_rejected_for_export(client: TestClient, seeded_app) -> None:  # type: ignore[no-untyped-def]
    from datetime import timedelta

    from app.database import utc_now
    from app.models import UserSession
    from tests.conftest import ORG_A_MANAGER, login

    headers = login(client, ORG_A_MANAGER)
    assert client.get("/api/tickets/export", headers=headers).status_code == 200
    with seeded_app.state.session_factory() as db:
        for session in db.query(UserSession).all():
            session.expires_at = utc_now() - timedelta(minutes=1)
        db.commit()
    response = client.get("/api/tickets/export", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert not response.headers["content-type"].startswith("text/csv")


def test_health_endpoint_is_public(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
