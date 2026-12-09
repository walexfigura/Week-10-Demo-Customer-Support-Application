from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from app.auth.authorization import Permission
from app.dependencies.auth import DatabaseSession, require_permission
from app.models import InternalNote, User
from app.schemas.notes import NoteCreate, NoteResponse
from app.services import note_service

router = APIRouter(prefix="/api/tickets/{ticket_id}/notes", tags=["notes"])

TicketId = Annotated[int, Path(ge=1)]


@router.get("", response_model=list[NoteResponse])
def list_notes(
    ticket_id: TicketId,
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.VIEW_NOTES))],
) -> list[InternalNote]:
    return note_service.get_ticket_notes(db, organization_id=user.organization_id, ticket_id=ticket_id)


@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def create_note(
    ticket_id: TicketId,
    payload: NoteCreate,
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.CREATE_NOTES))],
) -> InternalNote:
    return note_service.add_ticket_note(db, current_user=user, ticket_id=ticket_id, content=payload.content)
