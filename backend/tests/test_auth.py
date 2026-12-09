from fastapi.testclient import TestClient

from app.auth.passwords import hash_password, verify_password
from app.seed import DEMO_PASSWORD
from tests.conftest import ORG_A_AGENT, ORG_A_MANAGER, ORG_B_MANAGER, login


def test_valid_sign_in_returns_token_and_user(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"email": ORG_A_MANAGER, "password": DEMO_PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == ORG_A_MANAGER
    assert body["user"]["role"] == "support_manager"
    assert body["user"]["organization"]["name"] == "Alder Labs"
    assert "password_hash" not in body["user"]


def test_sign_in_email_is_case_insensitive(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login", json={"email": f"  {ORG_A_AGENT.upper()} ", "password": DEMO_PASSWORD}
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "support_agent"


def test_sign_in_with_wrong_password_is_rejected(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"email": ORG_A_MANAGER, "password": "wrong-password"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_sign_in_with_unknown_email_is_rejected_with_same_message(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login", json={"email": "nobody@alder.example", "password": DEMO_PASSWORD}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_sign_in_requires_email_and_password(client: TestClient) -> None:
    assert client.post("/api/auth/login", json={"email": ORG_A_MANAGER}).status_code == 422
    assert client.post("/api/auth/login", json={"email": "", "password": "x"}).status_code == 422


def test_sign_in_rejects_client_supplied_role_or_organization(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": ORG_A_AGENT, "password": DEMO_PASSWORD, "role": "support_manager"},
    )
    assert response.status_code == 422


def test_me_returns_authenticated_user(client: TestClient) -> None:
    headers = login(client, ORG_B_MANAGER)
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["organization"]["name"] == "Birch Outfitters"


def test_logout_revokes_session(client: TestClient) -> None:
    headers = login(client, ORG_A_MANAGER)
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.get("/api/tickets", headers=headers).status_code == 401


def test_logout_requires_authentication(client: TestClient) -> None:
    assert client.post("/api/auth/logout").status_code == 401


def test_password_hashing_round_trip() -> None:
    hashed = hash_password("correct horse")
    assert hashed.startswith("scrypt$")
    assert "correct horse" not in hashed
    assert verify_password("correct horse", hashed)
    assert not verify_password("wrong horse", hashed)
    assert not verify_password("anything", "malformed-hash")
