from sqlalchemy.orm import Session

from app.models import InternalNote, Organization, Ticket, TicketStatus, User, UserRole
from app.seed import seed_database


def _snapshot(db: Session) -> list[tuple[object, ...]]:
    return [
        (t.id, t.organization_id, t.subject, t.status, t.assigned_user_id, t.created_at, t.updated_at)
        for t in db.query(Ticket).order_by(Ticket.id)
    ]


def test_seed_is_deterministic(empty_db: Session, db: Session) -> None:
    seed_database(empty_db)
    assert _snapshot(empty_db) == _snapshot(db)


def test_seed_contents(db: Session) -> None:
    organizations = db.query(Organization).all()
    assert len(organizations) == 2
    for organization in organizations:
        roles = {u.role for u in db.query(User).filter(User.organization_id == organization.id)}
        assert roles == {UserRole.SUPPORT_MANAGER, UserRole.SUPPORT_AGENT}
        tickets = db.query(Ticket).filter(Ticket.organization_id == organization.id).all()
        assert len(tickets) >= 10
        assert {t.status for t in tickets} == set(TicketStatus)
        assert len({t.created_at.date() for t in tickets}) == len(tickets)
    assert db.query(InternalNote).count() > 0
    assert all(u.email.endswith(".example") for u in db.query(User))


def test_seed_refuses_to_run_twice(db: Session) -> None:
    import pytest

    with pytest.raises(RuntimeError):
        seed_database(db)
