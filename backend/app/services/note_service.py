"""Internal note business logic. Notes inherit their ticket's organization scope."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import utc_now
from app.models import InternalNote, User
from app.services.ticket_service import get_organization_ticket


def get_ticket_notes(db: Session, *, organization_id: int, ticket_id: int) -> list[InternalNote]:
    ticket = get_organization_ticket(db, organization_id=organization_id, ticket_id=ticket_id)
    statement = (
        select(InternalNote)
        .where(InternalNote.ticket_id == ticket.id)
        .order_by(InternalNote.created_at, InternalNote.id)
    )
    return list(db.scalars(statement).unique())


def add_ticket_note(db: Session, *, current_user: User, ticket_id: int, content: str) -> InternalNote:
    ticket = get_organization_ticket(db, organization_id=current_user.organization_id, ticket_id=ticket_id)
    note = InternalNote(ticket_id=ticket.id, author_id=current_user.id, content=content, created_at=utc_now())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note
