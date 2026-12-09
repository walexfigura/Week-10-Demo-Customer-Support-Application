"""Tests for the manager-only CSV export endpoint and the export service."""

import csv
import io
import re
from datetime import UTC, date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InternalNote, Ticket, TicketStatus, User
from app.services.ticket_export_service import (
    EXPORT_COLUMNS,
    export_filename,
    export_organization_tickets_csv,
    format_export_timestamp,
    neutralize_csv_cell,
)
from tests.conftest import organization_id

EXPORT_URL = "/api/tickets/export"
HEADER = ["id", "subject", "status", "created_at"]
ORG_A_COUNTS = {"open": 5, "pending": 3, "resolved": 4}
ORG_B_COUNTS = {"open": 5, "pending": 3, "resolved": 3}


def parse_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text, newline="")))


def export_rows(client: TestClient, headers: dict[str, str], **params: str) -> list[list[str]]:
    response = client.get(EXPORT_URL, headers=headers, params=params)
    assert response.status_code == 200, response.text
    rows = parse_csv(response.text)
    assert rows[0] == HEADER
    return rows[1:]


def org_ticket_ids(db: Session, name: str) -> set[int]:
    return set(db.scalars(select(Ticket.id).where(Ticket.organization_id == organization_id(db, name))))


def create_ticket(client: TestClient, headers: dict[str, str], subject: str) -> int:
    response = client.post(
        "/api/tickets",
        headers=headers,
        json={
            "subject": subject,
            "description": "Export test description",
            "customer_name": "Export Tester",
            "customer_email": "export.tester@customer.example",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


# --- Endpoint: access -------------------------------------------------------------------------


def test_manager_can_export_with_csv_headers(client: TestClient, org_a_manager: dict[str, str]) -> None:
    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"
    disposition = response.headers["content-disposition"]
    assert re.fullmatch(r'attachment; filename="tickets-all-\d{8}\.csv"', disposition)
    assert response.content.startswith(b"id,subject,status,created_at\r\n")
    assert not response.content.startswith(b"\xef\xbb\xbf")


@pytest.mark.parametrize("status", ["open", "pending", "resolved"])
def test_filename_includes_status(client: TestClient, org_a_manager: dict[str, str], status: str) -> None:
    response = client.get(EXPORT_URL, headers=org_a_manager, params={"status": status})
    assert response.status_code == 200
    assert re.fullmatch(
        rf'attachment; filename="tickets-{status}-\d{{8}}\.csv"', response.headers["content-disposition"]
    )


def test_agent_is_forbidden(client: TestClient, org_a_agent: dict[str, str]) -> None:
    response = client.get(EXPORT_URL, headers=org_a_agent)
    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/json")
    assert "content-disposition" not in response.headers
    assert "id,subject,status,created_at" not in response.text
    assert set(response.json()) == {"detail"}


def test_agent_is_forbidden_with_status_filter(client: TestClient, org_a_agent: dict[str, str]) -> None:
    response = client.get(EXPORT_URL, headers=org_a_agent, params={"status": "open"})
    assert response.status_code == 403


def test_export_route_is_not_parsed_as_ticket_id(client: TestClient, org_a_agent: dict[str, str]) -> None:
    # A 422 would mean "export" was matched by /{ticket_id}.
    assert client.get(EXPORT_URL, headers=org_a_agent).status_code == 403


# --- Endpoint: organization isolation ---------------------------------------------------------


def test_org_a_export_contains_only_org_a_tickets(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    ids = {int(row[0]) for row in export_rows(client, org_a_manager)}
    assert ids == org_ticket_ids(db, "Alder Labs")
    assert ids.isdisjoint(org_ticket_ids(db, "Birch Outfitters"))


def test_org_b_export_contains_only_org_b_tickets(
    client: TestClient, db: Session, org_b_manager: dict[str, str]
) -> None:
    ids = {int(row[0]) for row in export_rows(client, org_b_manager)}
    assert ids == org_ticket_ids(db, "Birch Outfitters")
    assert ids == set(range(13, 24))
    assert ids.isdisjoint(org_ticket_ids(db, "Alder Labs"))


def test_organization_query_parameters_are_ignored(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_b = organization_id(db, "Birch Outfitters")
    rows = export_rows(client, org_a_manager, organization_id=str(org_b), org=str(org_b))
    assert {int(row[0]) for row in rows} == org_ticket_ids(db, "Alder Labs")


# --- Endpoint: status filter and ordering -----------------------------------------------------


@pytest.mark.parametrize("status", ["open", "pending", "resolved"])
def test_status_filter_org_a(client: TestClient, org_a_manager: dict[str, str], status: str) -> None:
    rows = export_rows(client, org_a_manager, status=status)
    assert len(rows) == ORG_A_COUNTS[status]
    assert {row[2] for row in rows} == {status}


@pytest.mark.parametrize("status", ["open", "pending", "resolved"])
def test_status_filter_org_b(client: TestClient, org_b_manager: dict[str, str], status: str) -> None:
    rows = export_rows(client, org_b_manager, status=status)
    assert len(rows) == ORG_B_COUNTS[status]
    assert {row[2] for row in rows} == {status}
    assert all(13 <= int(row[0]) <= 23 for row in rows)


@pytest.mark.parametrize("value", ["closed", "OPEN", "", "all"])
def test_invalid_status_returns_422(client: TestClient, org_a_manager: dict[str, str], value: str) -> None:
    response = client.get(EXPORT_URL, headers=org_a_manager, params={"status": value})
    assert response.status_code == 422
    assert not response.headers["content-type"].startswith("text/csv")


def test_no_filter_returns_all_tickets(
    client: TestClient, org_a_manager: dict[str, str], org_b_manager: dict[str, str]
) -> None:
    assert len(export_rows(client, org_a_manager)) == 12
    assert len(export_rows(client, org_b_manager)) == 11


@pytest.mark.parametrize("status", [None, "open", "pending", "resolved"])
def test_rows_match_list_endpoint(
    client: TestClient, org_a_manager: dict[str, str], status: str | None
) -> None:
    params = {"status": status} if status else {}
    listed = client.get("/api/tickets", headers=org_a_manager, params=params).json()
    rows = export_rows(client, org_a_manager, **params)
    assert rows == [
        [str(ticket["id"]), ticket["subject"], ticket["status"], ticket["created_at"]] for ticket in listed
    ]


def test_empty_result_contains_only_header(client: TestClient, org_a_manager: dict[str, str]) -> None:
    pending = client.get("/api/tickets", headers=org_a_manager, params={"status": "pending"}).json()
    for ticket in pending:
        path = f"/api/tickets/{ticket['id']}"
        assert client.patch(path, headers=org_a_manager, json={"status": "open"}).status_code == 200
    response = client.get(EXPORT_URL, headers=org_a_manager, params={"status": "pending"})
    assert response.status_code == 200
    assert response.text == "id,subject,status,created_at\r\n"


# --- Endpoint: restricted data ----------------------------------------------------------------


def test_restricted_values_are_absent(client: TestClient, db: Session, org_a_manager: dict[str, str]) -> None:
    org_a = organization_id(db, "Alder Labs")
    text = client.get(EXPORT_URL, headers=org_a_manager).text
    tickets = list(db.scalars(select(Ticket).where(Ticket.organization_id == org_a)))
    users = list(db.scalars(select(User).where(User.organization_id == org_a)))
    org_a_ticket_ids = [ticket.id for ticket in tickets]
    notes = list(db.scalars(select(InternalNote).where(InternalNote.ticket_id.in_(org_a_ticket_ids))))
    assert notes, "seed data should contain internal notes"
    restricted: set[str] = set()
    for ticket in tickets:
        restricted |= {ticket.description, ticket.customer_name, ticket.customer_email}
    for user in users:
        restricted |= {user.display_name, user.email, user.password_hash}
    restricted |= {note.content for note in notes}
    for value in restricted:
        assert value not in text, value
    for forbidden_column in ("description", "customer", "assigned", "note", "password", "organization"):
        assert forbidden_column not in text.splitlines()[0]


# --- Endpoint: CSV quoting and formula neutralisation ------------------------------------------


@pytest.mark.parametrize(
    "subject",
    [
        "Refund, partial, urgent",
        'Customer says "it broke"',
        "Line one\nLine two",
        'Mixed, "quoted"\r\nand more',
    ],
)
def test_special_characters_round_trip(
    client: TestClient, org_a_manager: dict[str, str], subject: str
) -> None:
    ticket_id = create_ticket(client, org_a_manager, subject)
    rows = export_rows(client, org_a_manager)
    matching = [row for row in rows if row[0] == str(ticket_id)]
    assert len(matching) == 1
    assert matching[0][1] == subject
    assert len(matching[0]) == 4


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@"])
def test_formula_subjects_are_neutralised(
    client: TestClient, org_a_manager: dict[str, str], prefix: str
) -> None:
    subject = f'{prefix}HYPERLINK("http://evil.example","click")'
    ticket_id = create_ticket(client, org_a_manager, subject)
    rows = export_rows(client, org_a_manager)
    row = next(row for row in rows if row[0] == str(ticket_id))
    assert row[1] == "'" + subject
    # The JSON API still returns the stored subject unchanged.
    detail = client.get(f"/api/tickets/{ticket_id}", headers=org_a_manager).json()
    assert detail["subject"] == subject


# --- Service unit tests -----------------------------------------------------------------------


@pytest.mark.parametrize("value", ["=1+1", "+1", "-1", "@SUM(A1)", "\tcmd", "\rcmd", "=", "-"])
def test_neutralize_csv_cell_prefixes_formulas(value: str) -> None:
    assert neutralize_csv_cell(value) == "'" + value


@pytest.mark.parametrize("value", ["", "Hello", "1", "a=b", " =1", "'=1", "Refund, now", "ticket-1", "x@y"])
def test_neutralize_csv_cell_leaves_safe_values(value: str) -> None:
    assert neutralize_csv_cell(value) == value


def test_format_export_timestamp() -> None:
    assert format_export_timestamp(datetime(2026, 9, 1, 9, 0, tzinfo=UTC)) == "2026-09-01T09:00:00Z"
    plus_two = timezone(timedelta(hours=2))
    assert format_export_timestamp(datetime(2026, 9, 1, 11, 0, tzinfo=plus_two)) == "2026-09-01T09:00:00Z"


def test_export_filename() -> None:
    today = date(2026, 12, 9)
    assert export_filename(None, today) == "tickets-all-20261209.csv"
    assert export_filename(TicketStatus.PENDING, today) == "tickets-pending-20261209.csv"
    assert export_filename(TicketStatus.OPEN, today) == "tickets-open-20261209.csv"
    assert export_filename(TicketStatus.RESOLVED, today) == "tickets-resolved-20261209.csv"


def test_export_columns() -> None:
    assert EXPORT_COLUMNS == ("id", "subject", "status", "created_at")


def test_service_export_for_organization_without_tickets(empty_db: Session) -> None:
    assert export_organization_tickets_csv(empty_db, organization_id=1) == "id,subject,status,created_at\r\n"
