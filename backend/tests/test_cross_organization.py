"""Organization-level isolation: users must never read or change another organization's data."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import InternalNote, Ticket
from tests.conftest import organization_id


def _org_b_ticket_id(db: Session) -> int:
    org_b_id = organization_id(db, "Birch Outfitters")
    return db.query(Ticket).filter(Ticket.organization_id == org_b_id).order_by(Ticket.id).first().id  # type: ignore[union-attr]


def test_cannot_view_other_organization_ticket(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    response = client.get(f"/api/tickets/{_org_b_ticket_id(db)}", headers=org_a_manager)
    # Reported as not found so other organizations' ticket IDs are not disclosed.
    assert response.status_code == 404


def test_cannot_update_other_organization_ticket(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    ticket_id = _org_b_ticket_id(db)
    original_status = db.get(Ticket, ticket_id).status  # type: ignore[union-attr]
    new_status = "resolved" if original_status != "resolved" else "open"

    response = client.patch(f"/api/tickets/{ticket_id}", json={"status": new_status}, headers=org_a_manager)

    assert response.status_code == 404
    db.expire_all()
    assert db.get(Ticket, ticket_id).status == original_status  # type: ignore[union-attr]


def test_cannot_list_other_organization_notes(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    ticket_with_notes = (
        db.query(Ticket)
        .join(InternalNote)
        .filter(Ticket.organization_id == organization_id(db, "Birch Outfitters"))
        .first()
    )
    assert ticket_with_notes is not None
    response = client.get(f"/api/tickets/{ticket_with_notes.id}/notes", headers=org_a_agent)
    assert response.status_code == 404


def test_cannot_add_note_to_other_organization_ticket(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    ticket_id = _org_b_ticket_id(db)
    before = db.query(InternalNote).filter(InternalNote.ticket_id == ticket_id).count()

    response = client.post(
        f"/api/tickets/{ticket_id}/notes", json={"content": "Should not be saved"}, headers=org_a_agent
    )

    assert response.status_code == 404
    assert db.query(InternalNote).filter(InternalNote.ticket_id == ticket_id).count() == before


def test_status_filter_does_not_leak_other_organization_tickets(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_b_ids = {
        t.id
        for t in db.query(Ticket).filter(Ticket.organization_id == organization_id(db, "Birch Outfitters"))
    }
    for status in (None, "open", "pending", "resolved"):
        params = {"status": status} if status else {}
        ids = {t["id"] for t in client.get("/api/tickets", params=params, headers=org_a_manager).json()}
        assert ids.isdisjoint(org_b_ids)
