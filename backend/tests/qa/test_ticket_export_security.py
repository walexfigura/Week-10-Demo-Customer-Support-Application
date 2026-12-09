"""Independent security tests for GET /api/tickets/export (TC-03, TC-04, TC-05, TC-10, TC-11)."""

import csv
import io
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import utc_now
from app.models import InternalNote, Ticket, User, UserSession
from tests.conftest import ORG_A_AGENT, ORG_A_MANAGER, login, organization_id, user_by_email

EXPORT_URL = "/api/tickets/export"
HEADER = ["id", "subject", "status", "created_at"]
HEADER_TEXT = "id,subject,status,created_at"


def _rows(response: Any) -> list[list[str]]:
    parsed = list(csv.reader(io.StringIO(response.text, newline="")))
    assert parsed[0] == HEADER
    return parsed[1:]


def _org_tickets(db: Session, name: str) -> list[Ticket]:
    org_id = organization_id(db, name)
    return db.query(Ticket).filter(Ticket.organization_id == org_id).all()


def _assert_no_csv(response: Any) -> None:
    assert not response.headers.get("content-type", "").startswith("text/csv")
    assert HEADER_TEXT not in response.text


# TC-03 (AC-03)
@pytest.mark.parametrize("params", [{}, {"status": "open"}])
def test_agent_gets_403_without_csv(
    client: TestClient, db: Session, org_a_agent: dict[str, str], params: dict[str, str]
) -> None:
    response = client.get(EXPORT_URL, params=params, headers=org_a_agent)

    assert response.status_code == 403
    assert isinstance(response.json()["detail"], str)
    _assert_no_csv(response)
    for ticket in _org_tickets(db, "Alder Labs"):
        assert ticket.subject not in response.text


# TC-04 (AC-04)
def _assert_unauthorized(response: Any) -> None:
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    _assert_no_csv(response)


def test_export_without_token_returns_401(client: TestClient) -> None:
    _assert_unauthorized(client.get(EXPORT_URL))
    _assert_unauthorized(client.get(EXPORT_URL, params={"status": "open"}))


def test_export_with_forged_token_returns_401(client: TestClient) -> None:
    _assert_unauthorized(client.get(EXPORT_URL, headers={"Authorization": "Bearer not-a-real-token"}))


def test_export_with_expired_session_returns_401(client: TestClient, seeded_app) -> None:  # type: ignore[no-untyped-def]
    headers = login(client, ORG_A_MANAGER)
    assert client.get(EXPORT_URL, headers=headers).status_code == 200
    with seeded_app.state.session_factory() as db:
        for session in db.query(UserSession).all():
            session.expires_at = utc_now() - timedelta(minutes=1)
        db.commit()

    _assert_unauthorized(client.get(EXPORT_URL, headers=headers))


def test_export_after_logout_returns_401(client: TestClient) -> None:
    headers = login(client, ORG_A_MANAGER)
    assert client.post("/api/auth/logout", headers=headers).status_code == 204

    _assert_unauthorized(client.get(EXPORT_URL, headers=headers))


# TC-05 (AC-05)
@pytest.mark.parametrize("status", [None, "open", "pending", "resolved"])
def test_export_is_isolated_by_organization(
    client: TestClient,
    db: Session,
    org_a_manager: dict[str, str],
    org_b_manager: dict[str, str],
    status: str | None,
) -> None:
    org_a = [t for t in _org_tickets(db, "Alder Labs") if status is None or t.status == status]
    org_b = [t for t in _org_tickets(db, "Birch Outfitters") if status is None or t.status == status]
    params = {"status": status} if status else {}

    response_a = client.get(EXPORT_URL, params=params, headers=org_a_manager)
    response_b = client.get(EXPORT_URL, params=params, headers=org_b_manager)
    assert response_a.status_code == 200
    assert response_b.status_code == 200
    ids_a = {int(row[0]) for row in _rows(response_a)}
    ids_b = {int(row[0]) for row in _rows(response_b)}

    assert ids_a == {t.id for t in org_a}
    assert ids_b == {t.id for t in org_b}
    assert ids_a.isdisjoint(set(range(13, 24)))
    assert ids_b <= set(range(13, 24))
    for ticket in org_b:
        assert ticket.subject not in response_a.text
    for ticket in org_a:
        assert ticket.subject not in response_b.text
    if status is None:
        assert len(ids_a) == 12
        assert ids_b == set(range(13, 24))


@pytest.mark.parametrize("param_name", ["organization_id", "org_id", "organization"])
def test_spoofed_organization_params_are_ignored(
    client: TestClient, db: Session, org_a_manager: dict[str, str], param_name: str
) -> None:
    org_b_id = organization_id(db, "Birch Outfitters")
    baseline = client.get(EXPORT_URL, headers=org_a_manager)

    response = client.get(EXPORT_URL, params={param_name: str(org_b_id)}, headers=org_a_manager)

    assert response.status_code == 200
    assert response.text == baseline.text
    ids = {int(row[0]) for row in _rows(response)}
    assert ids == {t.id for t in _org_tickets(db, "Alder Labs")}
    assert ids.isdisjoint(set(range(13, 24)))


# TC-10 (AC-09)
def test_export_excludes_sensitive_data(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_a_tickets = sorted(_org_tickets(db, "Alder Labs"), key=lambda t: t.id)
    target = org_a_tickets[0]
    note = client.post(
        f"/api/tickets/{target.id}/notes", json={"content": "QA-SECRET-NOTE-123"}, headers=org_a_manager
    )
    assert note.status_code == 201

    agent = user_by_email(db, ORG_A_AGENT)
    for ticket in org_a_tickets[:3]:
        ticket.assigned_user_id = agent.id
    org_a_tickets[1].description = "QA-SECRET-DESCRIPTION-456"
    org_a_tickets[1].customer_name = "QA-SECRET-CUSTOMER-789"
    org_a_tickets[1].customer_email = "qa-secret-customer@qa-secret.example"
    db.commit()

    raw_token = org_a_manager["Authorization"].removeprefix("Bearer ")
    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 200
    text = response.text
    exported_ids = {int(row[0]) for row in _rows(response)}

    db.expire_all()
    subjects = " ".join(t.subject for t in db.query(Ticket).all())
    forbidden: set[str] = {
        "QA-SECRET-NOTE-123",
        "QA-SECRET-DESCRIPTION-456",
        "QA-SECRET-CUSTOMER-789",
        "qa-secret-customer@qa-secret.example",
        raw_token,
    }
    for ticket in db.query(Ticket).filter(Ticket.id.in_(exported_ids)):
        forbidden.update({ticket.description, ticket.customer_name, ticket.customer_email})
        if ticket.assigned_user is not None:
            forbidden.update({ticket.assigned_user.display_name, ticket.assigned_user.email})
        forbidden.update(
            n.content for n in db.query(InternalNote).filter(InternalNote.ticket_id == ticket.id)
        )
    for user in db.query(User).all():
        forbidden.update({user.email, user.password_hash, user.display_name})
    for session in db.query(UserSession).all():
        forbidden.add(session.token_hash)

    # Guard against accidental coincidences with legitimately exported subjects.
    coincidental = {value for value in forbidden if value in subjects}
    assert not coincidental, f"test data collides with subjects: {coincidental}"
    leaked = sorted(value for value in forbidden if value and value in text)
    assert leaked == []

    header = text.split("\r\n", 1)[0]
    assert header == HEADER_TEXT
    for column in ("description", "customer", "assigned", "note", "email", "password", "token"):
        assert column not in header


# TC-11 (AC-10)
FORMULA_SUBJECTS = ["=1+1", "+cmd", "-2", "@SUM(A1)", '=HYPERLINK("http://x")']


def test_formula_subjects_are_neutralised(client: TestClient, org_a_manager: dict[str, str]) -> None:
    created_ids: dict[int, str] = {}
    for subject in [*FORMULA_SUBJECTS, "Ordinary QA subject"]:
        response = client.post(
            "/api/tickets",
            json={
                "subject": subject,
                "description": "Formula injection probe.",
                "customer_name": "Formula Probe",
                "customer_email": "formula.probe@qa.example",
            },
            headers=org_a_manager,
        )
        assert response.status_code == 201, response.text
        created_ids[response.json()["id"]] = subject

    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 200
    rows = _rows(response)
    by_id = {int(row[0]): row for row in rows}

    for ticket_id, subject in created_ids.items():
        cell = by_id[ticket_id][1]
        if subject in FORMULA_SUBJECTS:
            assert cell == "'" + subject
        else:
            assert cell == subject
    for row in rows:
        for cell in row:
            assert not cell.startswith(("=", "+", "-", "@", "\t", "\r")), row
