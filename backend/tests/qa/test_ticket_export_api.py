"""Independent API tests for GET /api/tickets/export (TC-02, TC-06, TC-07, TC-08, TC-09, TC-13)."""

import csv
import io
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Ticket, TicketStatus
from tests.conftest import organization_id

EXPORT_URL = "/api/tickets/export"
HEADER_LINE = "id,subject,status,created_at\r\n"
HEADER = ["id", "subject", "status", "created_at"]
TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def _ticket_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "subject": "QA export ticket",
        "description": "Created by the independent QA export tests.",
        "customer_name": "Quinn Assurance",
        "customer_email": "quinn.assurance@qa.example",
    }
    payload.update(overrides)
    return payload


def _parse(response: Any) -> list[list[str]]:
    return list(csv.reader(io.StringIO(response.text, newline="")))


def _rows(response: Any) -> list[list[str]]:
    parsed = _parse(response)
    assert parsed[0] == HEADER
    return parsed[1:]


def _utc_dates_around_call() -> set[str]:
    now = datetime.now(UTC)
    return {(now - timedelta(minutes=1)).strftime("%Y%m%d"), (now + timedelta(minutes=1)).strftime("%Y%m%d")}


def _filename(response: Any) -> str:
    disposition = response.headers["content-disposition"]
    assert "attachment" in disposition.lower()
    match = re.search(r'filename="?([^";]+)"?', disposition)
    assert match, disposition
    return match.group(1)


# TC-02 (AC-02, AC-07)
def test_manager_export_all_tickets(client: TestClient, org_a_manager: dict[str, str]) -> None:
    dates = _utc_dates_around_call()
    response = client.get(EXPORT_URL, headers=org_a_manager)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    filename = _filename(response)
    match = re.fullmatch(r"tickets-all-(\d{8})\.csv", filename)
    assert match, filename
    assert match.group(1) in dates
    assert response.headers["cache-control"] == "no-store"

    rows = _rows(response)
    assert len(rows) == 12
    listed = client.get("/api/tickets", headers=org_a_manager).json()
    assert {int(row[0]) for row in rows} == {ticket["id"] for ticket in listed}


# TC-06 (AC-06)
@pytest.mark.parametrize(
    ("manager_fixture", "status", "expected_count"),
    [
        ("org_a_manager", "open", 5),
        ("org_a_manager", "pending", 3),
        ("org_a_manager", "resolved", 4),
        ("org_b_manager", "open", 5),
        ("org_b_manager", "pending", 3),
        ("org_b_manager", "resolved", 3),
    ],
)
def test_export_status_filter(
    client: TestClient, request: pytest.FixtureRequest, manager_fixture: str, status: str, expected_count: int
) -> None:
    headers: dict[str, str] = request.getfixturevalue(manager_fixture)
    dates = _utc_dates_around_call()

    response = client.get(EXPORT_URL, params={"status": status}, headers=headers)

    assert response.status_code == 200, response.text
    rows = _rows(response)
    assert len(rows) == expected_count
    assert {row[2] for row in rows} == {status}
    listed = client.get("/api/tickets", params={"status": status}, headers=headers).json()
    assert [int(row[0]) for row in rows] == [ticket["id"] for ticket in listed]
    match = re.fullmatch(rf"tickets-{status}-(\d{{8}})\.csv", _filename(response))
    assert match
    assert match.group(1) in dates


# TC-07 (AC-06)
@pytest.mark.parametrize("bad_status", ["closed", "OPEN", "open'--"])
def test_export_invalid_status_returns_422(
    client: TestClient, org_a_manager: dict[str, str], bad_status: str
) -> None:
    response = client.get(EXPORT_URL, params={"status": bad_status}, headers=org_a_manager)

    assert response.status_code == 422
    assert not response.headers["content-type"].startswith("text/csv")
    body = response.json()
    assert isinstance(body["detail"], list)
    assert "id,subject,status,created_at" not in response.text


def test_export_empty_status_matches_list_endpoint(client: TestClient, org_a_manager: dict[str, str]) -> None:
    listed = client.get("/api/tickets?status=", headers=org_a_manager)
    exported = client.get(f"{EXPORT_URL}?status=", headers=org_a_manager)

    assert exported.status_code == listed.status_code
    if listed.status_code == 422:
        assert "id,subject,status,created_at" not in exported.text
    else:
        rows = _rows(exported)
        assert [int(row[0]) for row in rows] == [ticket["id"] for ticket in listed.json()]


# TC-08 (AC-08)
def test_csv_structure_and_format(client: TestClient, org_a_manager: dict[str, str]) -> None:
    response = client.get(EXPORT_URL, headers=org_a_manager)
    assert response.status_code == 200

    raw = response.content
    assert not raw.startswith(b"\xef\xbb\xbf"), "export must not include a BOM"
    text = response.text
    assert text.startswith(HEADER_LINE)
    assert text.endswith("\r\n")
    # Seed subjects contain no newlines, so every line break must be CRLF.
    assert "\n" not in text.replace("\r\n", "")

    parsed = _parse(response)
    assert parsed.count(HEADER) == 1
    rows = parsed[1:]
    listed = client.get("/api/tickets", headers=org_a_manager).json()
    by_id = {ticket["id"]: ticket for ticket in listed}
    for row in rows:
        assert len(row) == 4, row
        assert re.fullmatch(r"\d+", row[0])
        ticket = by_id[int(row[0])]
        assert row[1] == ticket["subject"]
        assert row[2] == ticket["status"]
        assert row[2] in {"open", "pending", "resolved"}
        assert TIMESTAMP_PATTERN.match(row[3]), row[3]
        assert row[3] == ticket["created_at"]
    assert [int(row[0]) for row in rows] == [ticket["id"] for ticket in listed]


def test_csv_order_ties_broken_by_id_desc(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    first = client.post("/api/tickets", json=_ticket_payload(subject="QA tie one"), headers=org_a_manager)
    second = client.post("/api/tickets", json=_ticket_payload(subject="QA tie two"), headers=org_a_manager)
    assert first.status_code == 201
    assert second.status_code == 201
    ids = [first.json()["id"], second.json()["id"]]
    tie_time = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)
    for ticket in db.query(Ticket).filter(Ticket.id.in_(ids)):
        ticket.created_at = tie_time
    db.commit()

    response = client.get(EXPORT_URL, headers=org_a_manager)
    rows = _rows(response)

    assert [int(row[0]) for row in rows[:2]] == sorted(ids, reverse=True)
    assert rows[0][3] == rows[1][3] == "2030-01-01T12:00:00Z"
    listed = client.get("/api/tickets", headers=org_a_manager).json()
    assert [int(row[0]) for row in rows] == [ticket["id"] for ticket in listed]


# TC-09 (AC-08)
def test_empty_export_contains_only_header(
    client: TestClient, db: Session, org_a_manager: dict[str, str]
) -> None:
    org_a_id = organization_id(db, "Alder Labs")
    resolved = (
        db.query(Ticket)
        .filter(Ticket.organization_id == org_a_id, Ticket.status == TicketStatus.RESOLVED)
        .all()
    )
    assert resolved
    for ticket in resolved:
        ticket.status = TicketStatus.OPEN
    db.commit()

    response = client.get(EXPORT_URL, params={"status": "resolved"}, headers=org_a_manager)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.text == HEADER_LINE


def test_render_empty_csv_is_header_only() -> None:
    from app.services.ticket_export_service import render_tickets_csv

    assert render_tickets_csv([]) == HEADER_LINE


# TC-13 (AC-10)
@pytest.mark.parametrize("subject", ['a, "quoted"', "multi\nline", 'comma, newline\nand "quote"'])
def test_api_subject_round_trips_through_csv(
    client: TestClient, org_a_manager: dict[str, str], subject: str
) -> None:
    created = client.post("/api/tickets", json=_ticket_payload(subject=subject), headers=org_a_manager)
    if created.status_code == 422 and "\n" in subject:
        pytest.skip("Subject validation rejects newlines; covered by the service unit test (TC-12).")
    assert created.status_code == 201, created.text
    ticket_id = created.json()["id"]
    stored_subject = created.json()["subject"]

    response = client.get(EXPORT_URL, headers=org_a_manager)
    rows = _rows(response)

    assert len(rows) == 13
    matching = [row for row in rows if int(row[0]) == ticket_id]
    assert len(matching) == 1
    assert len(matching[0]) == 4
    assert matching[0][1] == stored_subject
