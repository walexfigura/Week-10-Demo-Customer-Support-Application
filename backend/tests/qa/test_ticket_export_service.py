"""TC-12 (AC-10, AC-08): pure CSV helpers in the ticket export service."""

import csv
import io
from datetime import UTC, date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.models import TicketStatus
from app.services import ticket_export_service


@pytest.mark.parametrize("value", ["=x", "+x", "-x", "@x", "\tx", "\rx"])
def test_formula_prefixes_get_leading_quote(value: str) -> None:
    assert ticket_export_service.neutralize_csv_cell(value) == "'" + value


@pytest.mark.parametrize("value", ["x=1", "", "normal", "'already", "1-2", "a@b"])
def test_safe_values_are_unchanged(value: str) -> None:
    assert ticket_export_service.neutralize_csv_cell(value) == value


def test_export_columns() -> None:
    assert tuple(ticket_export_service.EXPORT_COLUMNS) == ("id", "subject", "status", "created_at")


def _ticket(ticket_id: int, subject: str, created_at: datetime, status: TicketStatus = TicketStatus.OPEN):
    return SimpleNamespace(
        id=ticket_id,
        subject=subject,
        status=status,
        created_at=created_at,
        # Restricted attributes that must never be written.
        description="SERVICE-SECRET-DESCRIPTION",
        customer_name="SERVICE-SECRET-NAME",
        customer_email="service-secret@qa.example",
    )


ROUND_TRIP_SUBJECTS = ['a, "quoted"', "line1\nline2", "comma,only", '"start', "crlf\r\ninside"]
FORMULA_SUBJECTS = ["\t=tab", "=SUM(A1)", "-negative", "@at", "+plus"]


def test_render_round_trips_through_csv_reader() -> None:
    created = datetime(2026, 9, 1, 9, 0, tzinfo=UTC)
    subjects = ROUND_TRIP_SUBJECTS + FORMULA_SUBJECTS
    tickets = [_ticket(i + 1, subject, created) for i, subject in enumerate(subjects)]

    text = ticket_export_service.render_tickets_csv(tickets)  # type: ignore[arg-type]
    parsed = list(csv.reader(io.StringIO(text, newline="")))

    assert parsed[0] == ["id", "subject", "status", "created_at"]
    rows = parsed[1:]
    assert len(rows) == len(tickets)
    for row, ticket in zip(rows, tickets, strict=True):
        assert len(row) == 4
        assert row[0] == str(ticket.id)
        assert row[2] == "open"
        assert row[3] == "2026-09-01T09:00:00Z"
        if ticket.subject in FORMULA_SUBJECTS:
            assert row[1] == "'" + ticket.subject
        else:
            assert row[1] == ticket.subject
    assert "SERVICE-SECRET" not in text
    assert "service-secret" not in text
    assert text.startswith("id,subject,status,created_at\r\n")


def test_render_preserves_input_order_and_status_values() -> None:
    created = datetime(2026, 9, 1, 9, 0, tzinfo=UTC)
    tickets = [
        _ticket(9, "nine", created, TicketStatus.RESOLVED),
        _ticket(3, "three", created, TicketStatus.PENDING),
    ]
    rows = list(csv.reader(io.StringIO(ticket_export_service.render_tickets_csv(tickets), newline="")))[1:]  # type: ignore[arg-type]
    assert [row[0] for row in rows] == ["9", "3"]
    assert [row[2] for row in rows] == ["resolved", "pending"]


def test_format_timestamp_aware_utc() -> None:
    assert (
        ticket_export_service.format_export_timestamp(datetime(2026, 9, 1, 9, 0, tzinfo=UTC))
        == "2026-09-01T09:00:00Z"
    )


def test_format_timestamp_converts_other_offsets_to_utc() -> None:
    value = datetime(2026, 9, 1, 11, 30, tzinfo=timezone(timedelta(hours=2)))
    assert ticket_export_service.format_export_timestamp(value) == "2026-09-01T09:30:00Z"


def test_format_timestamp_with_microseconds() -> None:
    result = ticket_export_service.format_export_timestamp(datetime(2026, 9, 1, 9, 0, 0, 123456, tzinfo=UTC))
    assert result == "2026-09-01T09:00:00.123456Z"


def test_format_timestamp_naive_returns_z_string() -> None:
    result = ticket_export_service.format_export_timestamp(datetime(2026, 9, 1, 9, 0))
    assert result.endswith("Z")
    assert "+" not in result


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (None, "tickets-all-20261209.csv"),
        (TicketStatus.OPEN, "tickets-open-20261209.csv"),
        (TicketStatus.PENDING, "tickets-pending-20261209.csv"),
        (TicketStatus.RESOLVED, "tickets-resolved-20261209.csv"),
    ],
)
def test_export_filename(status: TicketStatus | None, expected: str) -> None:
    assert ticket_export_service.export_filename(status, date(2026, 12, 9)) == expected
