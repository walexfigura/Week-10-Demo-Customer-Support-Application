from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.auth.authorization import Permission
from app.database import utc_now
from app.dependencies.auth import DatabaseSession, require_permission
from app.models import Ticket, TicketStatus, User
from app.schemas.tickets import TicketCreate, TicketDetail, TicketSummary, TicketUpdate
from app.services import ticket_export_service, ticket_service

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


# Must be declared before "/{ticket_id}" so that "export" is not parsed as a ticket ID.
@router.get("/export", response_class=Response, responses={200: {"content": {"text/csv": {}}}})
def export_tickets(
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.EXPORT_TICKETS))],
    status_filter: Annotated[
        TicketStatus | None,
        Query(alias="status", description="Only export tickets with this status."),
    ] = None,
) -> Response:
    csv_text = ticket_export_service.export_organization_tickets_csv(
        db, organization_id=user.organization_id, status=status_filter
    )
    filename = ticket_export_service.export_filename(status_filter, utc_now().date())
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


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
