from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import InternalNote, Ticket
from tests.conftest import ORG_A_AGENT, organization_id, user_by_email


def _org_a_ticket_with_notes(db: Session) -> Ticket:
    ticket = (
        db.query(Ticket)
        .join(InternalNote)
        .filter(Ticket.organization_id == organization_id(db, "Alder Labs"))
        .first()
    )
    assert ticket is not None
    return ticket


def test_list_notes_in_chronological_order(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    ticket = _org_a_ticket_with_notes(db)
    notes = client.get(f"/api/tickets/{ticket.id}/notes", headers=org_a_manager).json()
    assert len(notes) == len(ticket.notes)
    assert [n["created_at"] for n in notes] == sorted(n["created_at"] for n in notes)
    assert {"id", "ticket_id", "content", "author", "created_at"} <= set(notes[0])


def test_create_note_records_authenticated_author(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    ticket = _org_a_ticket_with_notes(db)
    agent = user_by_email(db, ORG_A_AGENT)

    response = client.post(
        f"/api/tickets/{ticket.id}/notes", json={"content": "  Called the customer.  "}, headers=org_a_agent
    )

    assert response.status_code == 201
    body = response.json()
    assert body["content"] == "Called the customer."
    assert body["author"]["id"] == agent.id
    listed = client.get(f"/api/tickets/{ticket.id}/notes", headers=org_a_agent).json()
    assert listed[-1]["id"] == body["id"]


def test_create_note_rejects_blank_or_oversized_content(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    ticket = _org_a_ticket_with_notes(db)
    for content in ("", "   ", "x" * 5001):
        response = client.post(
            f"/api/tickets/{ticket.id}/notes", json={"content": content}, headers=org_a_agent
        )
        assert response.status_code == 422


def test_create_note_rejects_client_supplied_author(
    client: TestClient, db: Session, org_a_agent: dict[str, str]
) -> None:
    ticket = _org_a_ticket_with_notes(db)
    response = client.post(
        f"/api/tickets/{ticket.id}/notes", json={"content": "Hi", "author_id": 1}, headers=org_a_agent
    )
    assert response.status_code == 422


def test_notes_for_missing_ticket_return_404(client: TestClient, org_a_agent: dict[str, str]) -> None:
    assert client.get("/api/tickets/999999/notes", headers=org_a_agent).status_code == 404
    assert (
        client.post("/api/tickets/999999/notes", json={"content": "x"}, headers=org_a_agent).status_code
        == 404
    )
