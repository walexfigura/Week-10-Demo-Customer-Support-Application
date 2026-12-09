from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.auth.authorization import Permission
from app.dependencies.auth import DatabaseSession, require_permission
from app.models import Ticket, TicketStatus, User
from app.schemas.tickets import TicketCreate, TicketDetail, TicketSummary, TicketUpdate
from app.services import ticket_service

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

TicketId = Annotated[int, Path(ge=1)]


@router.get("", response_model=list[TicketSummary])
def list_tickets(
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.VIEW_TICKETS))],
    status_filter: Annotated[
        TicketStatus | None,
        Query(alias="status", description="Only return tickets with this status."),
    ] = None,
) -> list[Ticket]:
    return ticket_service.get_organization_tickets(
        db, organization_id=user.organization_id, status=status_filter
    )


@router.post("", response_model=TicketDetail, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.CREATE_TICKETS))],
) -> Ticket:
    return ticket_service.create_ticket(db, current_user=user, data=payload)


@router.get("/{ticket_id}", response_model=TicketDetail)
def get_ticket(
    ticket_id: TicketId,
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.VIEW_TICKETS))],
) -> Ticket:
    return ticket_service.get_organization_ticket(
        db, organization_id=user.organization_id, ticket_id=ticket_id
    )


@router.patch("/{ticket_id}", response_model=TicketDetail)
def update_ticket(
    ticket_id: TicketId,
    payload: TicketUpdate,
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.UPDATE_TICKETS))],
) -> Ticket:
    return ticket_service.update_ticket(db, current_user=user, ticket_id=ticket_id, data=payload)
