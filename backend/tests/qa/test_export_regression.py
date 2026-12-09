"""TC-21 (AC-14, AC-02): route ordering and baseline endpoint behaviour for both roles."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Ticket
from tests.conftest import organization_id

ROLES = ["org_a_manager", "org_a_agent"]


def _payload() -> dict[str, object]:
    return {
        "subject": "QA regression ticket",
        "description": "Checks baseline behaviour is unchanged.",
        "customer_name": "Regression Customer",
        "customer_email": "regression.customer@qa.example",
    }


def test_export_route_not_captured_by_ticket_id_route(
    client: TestClient, org_a_manager: dict[str, str]
) -> None:
    response = client.get("/api/tickets/export", headers=org_a_manager)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")


def test_agent_export_is_forbidden_not_route_error(client: TestClient, org_a_agent: dict[str, str]) -> None:
    response = client.get("/api/tickets/export", headers=org_a_agent)
    assert response.status_code == 403


@pytest.mark.parametrize("role", ROLES)
def test_baseline_endpoints_unchanged(
    client: TestClient, db: Session, request: pytest.FixtureRequest, role: str
) -> None:
    headers: dict[str, str] = request.getfixturevalue(role)
    org_a_id = organization_id(db, "Alder Labs")
    org_b_id = organization_id(db, "Birch Outfitters")
    own_id = db.query(Ticket.id).filter(Ticket.organization_id == org_a_id).order_by(Ticket.id).first()[0]  # type: ignore[index]
    other_id = db.query(Ticket.id).filter(Ticket.organization_id == org_b_id).order_by(Ticket.id).first()[0]  # type: ignore[index]

    listed = client.get("/api/tickets", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 12
    assert client.get("/api/tickets", params={"status": "open"}, headers=headers).status_code == 200
    assert client.get("/api/tickets", params={"status": "closed"}, headers=headers).status_code == 422

    detail = client.get(f"/api/tickets/{own_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == own_id
    assert client.get(f"/api/tickets/{other_id}", headers=headers).status_code == 404
    assert client.get("/api/tickets/999999", headers=headers).status_code == 404
    assert client.get("/api/tickets/not-a-number", headers=headers).status_code == 422

    created = client.post("/api/tickets", json=_payload(), headers=headers)
    assert created.status_code == 201
    new_id = created.json()["id"]
    assert (
        client.post(
            "/api/tickets", json={**_payload(), "organization_id": org_b_id}, headers=headers
        ).status_code
        == 422
    )

    patched = client.patch(f"/api/tickets/{new_id}", json={"status": "pending"}, headers=headers)
    assert patched.status_code == 200
    assert patched.json()["status"] == "pending"
    assert (
        client.patch(f"/api/tickets/{other_id}", json={"status": "pending"}, headers=headers).status_code
        == 404
    )

    assert client.get(f"/api/tickets/{own_id}/notes", headers=headers).status_code == 200
    note = client.post(
        f"/api/tickets/{own_id}/notes", json={"content": "QA regression note"}, headers=headers
    )
    assert note.status_code == 201
    assert client.get(f"/api/tickets/{other_id}/notes", headers=headers).status_code == 404
    assert (
        client.post(f"/api/tickets/{other_id}/notes", json={"content": "x"}, headers=headers).status_code
        == 404
    )

    assert client.get("/api/users", headers=headers).status_code == 200
