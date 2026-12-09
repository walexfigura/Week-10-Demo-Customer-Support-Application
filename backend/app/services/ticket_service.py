"""Ticket business logic.

Every function is scoped to an organization. Callers must pass the organization
ID of the *authenticated* user (``current_user.organization_id``), never an ID
taken from the request.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import utc_now
from app.errors import DomainValidationError, NotFoundError
from app.models import Ticket, TicketStatus, User
from app.schemas.tickets import TicketCreate, TicketUpdate
from app.services.user_service import get_organization_user


def get_organization_tickets(
    db: Session,
    *,
    organization_id: int,
    status: TicketStatus | None = None,
) -> list[Ticket]:
    """Return the organization's tickets, newest first, optionally filtered by status.

    When ``status`` is ``None`` all of the organization's tickets are returned.
    Tickets belonging to other organizations are never returned.
    """
    statement = select(Ticket).where(Ticket.organization_id == organization_id)
    if status is not None:
        statement = statement.where(Ticket.status == status)
    statement = statement.order_by(Ticket.created_at.desc(), Ticket.id.desc())
    return list(db.scalars(statement).unique())


def get_organization_ticket(db: Session, *, organization_id: int, ticket_id: int) -> Ticket:
    """Return one ticket owned by the organization or raise ``NotFoundError``.

    Tickets owned by other organizations are reported as not found so their
    existence is not disclosed.
    """
    ticket = db.scalar(
        select(Ticket).where(Ticket.id == ticket_id, Ticket.organization_id == organization_id)
    )
    if ticket is None:
        raise NotFoundError("Ticket not found.")
    return ticket


def _validate_assignee(db: Session, *, organization_id: int, assigned_user_id: int | None) -> None:
    if assigned_user_id is None:
        return
    if get_organization_user(db, organization_id=organization_id, user_id=assigned_user_id) is None:
        raise DomainValidationError("Assigned user must be a member of your organization.")


def create_ticket(db: Session, *, current_user: User, data: TicketCreate) -> Ticket:
    organization_id = current_user.organization_id
    _validate_assignee(db, organization_id=organization_id, assigned_user_id=data.assigned_user_id)
    now = utc_now()
    ticket = Ticket(
        organization_id=organization_id,
        subject=data.subject,
        description=data.description,
        customer_name=data.customer_name,
        customer_email=data.customer_email.lower(),
        status=data.status,
        assigned_user_id=data.assigned_user_id,
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    db.commit()
    return get_organization_ticket(db, organization_id=organization_id, ticket_id=ticket.id)


def update_ticket(db: Session, *, current_user: User, ticket_id: int, data: TicketUpdate) -> Ticket:
    organization_id = current_user.organization_id
    ticket = get_organization_ticket(db, organization_id=organization_id, ticket_id=ticket_id)
    changes = data.model_dump(exclude_unset=True)
    if "assigned_user_id" in changes:
        _validate_assignee(db, organization_id=organization_id, assigned_user_id=changes["assigned_user_id"])
    if "customer_email" in changes:
        changes["customer_email"] = changes["customer_email"].lower()
    for field, value in changes.items():
        setattr(ticket, field, value)
    ticket.updated_at = utc_now()
    db.commit()
    db.expire(ticket, ["assigned_user"])
    return get_organization_ticket(db, organization_id=organization_id, ticket_id=ticket.id)
