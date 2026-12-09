"""CSV export of an organization's tickets.

Only an allow-list of ticket attributes is exported (``EXPORT_COLUMNS``). Callers
must pass the organization ID of the *authenticated* user, never an ID taken from
the request. Ticket selection, status filtering and ordering are delegated to
``ticket_service.get_organization_tickets``.
"""

import csv
import io
from collections.abc import Iterable
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app.models import Ticket, TicketStatus
from app.services import ticket_service

EXPORT_COLUMNS: tuple[str, ...] = ("id", "subject", "status", "created_at")

# Cells starting with these characters may be interpreted as formulas by spreadsheet applications.
FORMULA_PREFIXES: tuple[str, ...] = ("=", "+", "-", "@", "\t", "\r")


def neutralize_csv_cell(value: str) -> str:
    """Prefix a single quote to cells that a spreadsheet could treat as a formula."""
    return "'" + value if value.startswith(FORMULA_PREFIXES) else value


def format_export_timestamp(value: datetime) -> str:
    """ISO 8601 UTC with a ``Z`` suffix, matching the JSON API's datetime format."""
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _ticket_row(ticket: Ticket) -> list[str]:
    status = ticket.status.value if isinstance(ticket.status, TicketStatus) else str(ticket.status)
    cells = [str(ticket.id), ticket.subject, status, format_export_timestamp(ticket.created_at)]
    return [neutralize_csv_cell(cell) for cell in cells]


def render_tickets_csv(tickets: Iterable[Ticket]) -> str:
    """Render the header row and one row per ticket (CRLF line endings, minimal quoting)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_MINIMAL)
    writer.writerow([neutralize_csv_cell(column) for column in EXPORT_COLUMNS])
    for ticket in tickets:
        writer.writerow(_ticket_row(ticket))
    return buffer.getvalue()


def export_organization_tickets_csv(
    db: Session, *, organization_id: int, status: TicketStatus | None = None
) -> str:
    tickets = ticket_service.get_organization_tickets(db, organization_id=organization_id, status=status)
    return render_tickets_csv(tickets)


def export_filename(status: TicketStatus | None, today: date) -> str:
    return f"tickets-{status.value if status else 'all'}-{today:%Y%m%d}.csv"
