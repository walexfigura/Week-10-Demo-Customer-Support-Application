import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Ticket
from tests.conftest import ORG_A_AGENT, ORG_B_AGENT, organization_id, user_by_email


def _ticket_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "subject": "Cannot download receipt",
        "description": "The receipt download button returns an error.",
        "customer_name": "Test Customer",
        "customer_email": "Test.Customer@Example.test",
    }
    payload.update(overrides)
    return payload


def test_list_returns_only_own_organization_tickets(
    client: TestClient, db: Session, org_a_manager: dict[str, str], org_b_manager: dict[str, str]
) -> None:
    org_a_id = organization_id(db, "Alder Labs")
    org_b_id = organization_id(db, "Birch Outfitters")
    expected_a = db.query(Ticket).filter(Ticket.organization_id == org_a_id).count()
    expected_b = db.query(Ticket).filter(Ticket.organization_id == org_b_id).count()

    tickets_a = client.get("/api/tickets", headers=org_a_manager).json()
    tickets_b = client.get("/api/tickets", headers=org_b_manager).json()

    assert len(tickets_a) == expected_a
    assert len(tickets_b) == expected_b
    ids_a = {ticket["id"] for ticket in tickets_a}
    ids_b = {ticket["id"] for ticket in tickets_b}
    assert ids_a.isdisjoint(ids_b)
    assert ids_a == {t.id for t in db.query(Ticket).filter(Ticket.organization_id == org_a_id)}


def test_list_tickets_are_sorted_newest_first(client: TestClient, org_a_manager: dict[str, str]) -> None:
    created = [ticket["created_at"] for ticket in client.get("/api/tickets", headers=org_a_manager).json()]
    assert created == sorted(created, reverse=True)


@pytest.mark.parametrize("status", ["open", "pending", "resolved"])
def test_filter_by_status(client: TestClient, db: Session, org_a_agent: dict[str, str], status: str) -> None:
    org_a_id = organization_id(db, "Alder Labs")
    expected = {
        t.id for t in db.query(Ticket).filter(Ticket.organization_id == org_a_id, Ticket.status == status)
    }

    response = client.get("/api/tickets", params={"status": status}, headers=org_a_agent)

    assert response.status_code == 200
    tickets = response.json()
    assert tickets, f"seed data should include {status} tickets"
    assert {ticket["status"] for ticket in tickets} == {status}
    assert {ticket["id"] for ticket in tickets} == expected


def test_filter_open_tickets(client: TestClient, org_a_agent: dict[str, str]) -> None:
    tickets = client.get("/api/tickets?status=open", headers=org_a_agent).json()
    assert tickets and all(ticket["status"] == "open" for ticket in tickets)


def test_filter_pending_tickets(client: TestClient, org_a_agent: dict[str, str]) -> None:
    tickets = client.get("/api/tickets?status=pending", headers=org_a_agent).json()
    assert tickets and all(ticket["status"] == "pending" for ticket in tickets)


def test_filter_resolved_tickets(client: TestClient, org_a_agent: dict[str, str]) -> None:
    tickets = client.get("/api/tickets?status=resolved", headers=org_a_agent).json()
    assert tickets and all(ticket["status"] == "resolved" for ticket in tickets)


def test_filtered_results_partition_unfiltered_results(
    client: TestClient, org_b_manager: dict[str, str]
) -> None:
    all_ids = {t["id"] for t in client.get("/api/tickets", headers=org_b_manager).json()}
    filtered_ids: set[int] = set()
    for status in ("open", "pending", "resolved"):
        filtered_ids |= {
            t["id"] for t in client.get(f"/api/tickets?status={status}", headers=org_b_manager).json()
        }
    assert filtered_ids == all_ids


@pytest.mark.parametrize("bad_status", ["closed", "OPEN", "", "open,pending"])
def test_invalid_status_filter_is_rejected(
    client: TestClient, org_a_manager: dict[str, str], bad_status: str
) -> None:
    response = client.get("/api/tickets", params={"status": bad_status}, headers=org_a_manager)
    assert response.status_code == 422


def test_ticket_summary_shape(client: TestClient, org_a_manager: dict[str, str]) -> None:
    ticket = client.get("/api/tickets", headers=org_a_manager).json()[0]
    assert set(ticket) == {
        "id",
        "subject",
        "status",
        "customer_name",
        "assigned_user",
        "created_at",
        "updated_at",
    }


def test_get_ticket_details(client: TestClient, org_a_manager: dict[str, str]) -> None:
    ticket_id = client.get("/api/tickets", headers=org_a_manager).json()[0]["id"]

    response = client.get(f"/api/tickets/{ticket_id}", headers=org_a_manager)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == ticket_id
    for field in ("subject", "description", "status", "customer_email", "created_at", "updated_at"):
        assert body[field]


def test_get_missing_ticket_returns_404(client: TestClient, org_a_manager: dict[str, str]) -> None:
    response = client.get("/api/tickets/999999", headers=org_a_manager)
    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found."


def test_create_ticket(client: TestClient, db: Session, org_a_agent: dict[str, str]) -> None:
    agent = user_by_email(db, ORG_A_AGENT)

    response = client.post(
        "/api/tickets", json=_ticket_payload(assigned_user_id=agent.id), headers=org_a_agent
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "open"
    assert body["organization_id"] == agent.organization_id
    assert body["customer_email"] == "test.customer@example.test"
    assert body["assigned_user"]["id"] == agent.id
    listed = client.get("/api/tickets?status=open", headers=org_a_agent).json()
    assert body["id"] in {ticket["id"] for ticket in listed}


def test_create_ticket_trims_and_validates_fields(client: TestClient, org_a_agent: dict[str, str]) -> None:
    trimmed = client.post("/api/tickets", json=_ticket_payload(subject="  Spaced  "), headers=org_a_agent)
    assert trimmed.json()["subject"] == "Spaced"

    for overrides in (
        {"subject": "   "},
        {"subject": "x" * 201},
        {"description": ""},
        {"customer_email": "not-an-email"},
        {"status": "closed"},
    ):
        response = client.post("/api/tickets", json=_ticket_payload(**overrides), headers=org_a_agent)
        assert response.status_code == 422, overrides


def test_create_ticket_rejects_client_supplied_organization(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    org_b_id = organization_id(db, "Birch Outfitters")
    response = client.post(
        "/api/tickets", json=_ticket_payload(organization_id=org_b_id), headers=org_a_agent
    )
    assert response.status_code == 422
    assert db.query(Ticket).filter(Ticket.subject == "Cannot download receipt").count() == 0


def test_create_ticket_rejects_assignee_from_another_organization(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    org_b_agent = user_by_email(db, ORG_B_AGENT)
    response = client.post(
        "/api/tickets", json=_ticket_payload(assigned_user_id=org_b_agent.id), headers=org_a_agent
    )
    assert response.status_code == 422
    assert "organization" in response.json()["detail"]


def test_update_ticket_status(client: TestClient, org_a_agent: dict[str, str]) -> None:
    ticket = client.get("/api/tickets?status=open", headers=org_a_agent).json()[0]

    response = client.patch(f"/api/tickets/{ticket['id']}", json={"status": "resolved"}, headers=org_a_agent)

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"
    assert response.json()["updated_at"] > ticket["updated_at"]
    resolved_ids = {t["id"] for t in client.get("/api/tickets?status=resolved", headers=org_a_agent).json()}
    open_ids = {t["id"] for t in client.get("/api/tickets?status=open", headers=org_a_agent).json()}
    assert ticket["id"] in resolved_ids
    assert ticket["id"] not in open_ids


def test_update_ticket_fields_and_assignment(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    ticket_id = client.get("/api/tickets", headers=org_a_manager).json()[0]["id"]
    agent = user_by_email(db, ORG_A_AGENT)

    updated = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"subject": "Updated subject", "assigned_user_id": agent.id},
        headers=org_a_manager,
    ).json()
    assert updated["subject"] == "Updated subject"
    assert updated["assigned_user"]["id"] == agent.id

    unassigned = client.patch(
        f"/api/tickets/{ticket_id}", json={"assigned_user_id": None}, headers=org_a_manager
    ).json()
    assert unassigned["assigned_user"] is None
    assert unassigned["subject"] == "Updated subject"


@pytest.mark.parametrize(
    "payload",
    [{}, {"status": "closed"}, {"status": None}, {"subject": ""}, {"subject": None}],
)
def test_update_rejects_invalid_payloads(
    client: TestClient, org_a_manager: dict[str, str], payload: dict[str, object]
) -> None:
    ticket_id = client.get("/api/tickets", headers=org_a_manager).json()[0]["id"]
    response = client.patch(f"/api/tickets/{ticket_id}", json=payload, headers=org_a_manager)
    assert response.status_code == 422


def test_update_cannot_change_ticket_organization(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_a_id = organization_id(db, "Alder Labs")
    org_b_id = organization_id(db, "Birch Outfitters")
    ticket_id = client.get("/api/tickets", headers=org_a_manager).json()[0]["id"]

    response = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"organization_id": org_b_id, "status": "pending"},
        headers=org_a_manager,
    )

    assert response.status_code == 422
    db.expire_all()
    ticket = db.get(Ticket, ticket_id)
    assert ticket is not None
    assert ticket.organization_id == org_a_id


def test_update_rejects_assignee_from_another_organization(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    ticket_id = client.get("/api/tickets", headers=org_a_manager).json()[0]["id"]
    org_b_agent = user_by_email(db, ORG_B_AGENT)
    response = client.patch(
        f"/api/tickets/{ticket_id}", json={"assigned_user_id": org_b_agent.id}, headers=org_a_manager
    )
    assert response.status_code == 422


def test_list_organization_users_is_scoped(
    client: TestClient, org_a_agent: dict[str, str], org_b_manager: dict[str, str]
) -> None:
    users_a = client.get("/api/users", headers=org_a_agent).json()
    users_b = client.get("/api/users", headers=org_b_manager).json()
    assert {u["email"].split("@")[1] for u in users_a} == {"alder.example"}
    assert {u["email"].split("@")[1] for u in users_b} == {"birch.example"}
    assert {u["role"] for u in users_a} == {"support_manager", "support_agent"}
