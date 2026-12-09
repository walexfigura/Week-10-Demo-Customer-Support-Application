"""Tests for the reusable authorization module and database-level safeguards."""

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.authorization import (
    ROLE_PERMISSIONS,
    Permission,
    ensure_permission,
    ensure_same_organization,
    has_permission,
)
from app.errors import NotFoundError, PermissionDeniedError
from app.models import Ticket, User, UserRole
from tests.conftest import ORG_A_AGENT, ORG_A_MANAGER, ORG_B_AGENT, organization_id, user_by_email


def test_every_role_has_an_explicit_permission_set() -> None:
    assert set(ROLE_PERMISSIONS) == set(UserRole)


STANDARD_PERMISSIONS = [permission for permission in Permission if permission != Permission.EXPORT_TICKETS]


@pytest.mark.parametrize("email", [ORG_A_MANAGER, ORG_A_AGENT])
@pytest.mark.parametrize("permission", STANDARD_PERMISSIONS)
def test_support_roles_have_ticket_permissions(db: Session, email: str, permission: Permission) -> None:
    user = user_by_email(db, email)
    assert has_permission(user, permission)
    ensure_permission(user, permission)


def test_manager_can_export_tickets(db: Session) -> None:
    manager = user_by_email(db, ORG_A_MANAGER)
    assert has_permission(manager, Permission.EXPORT_TICKETS)
    ensure_permission(manager, Permission.EXPORT_TICKETS)


def test_agent_cannot_export_tickets(db: Session) -> None:
    agent = user_by_email(db, ORG_A_AGENT)
    assert not has_permission(agent, Permission.EXPORT_TICKETS)
    with pytest.raises(PermissionDeniedError):
        ensure_permission(agent, Permission.EXPORT_TICKETS)


def test_export_permission_is_manager_only_in_role_mapping() -> None:
    assert Permission.EXPORT_TICKETS.value == "tickets:export"
    assert Permission.EXPORT_TICKETS in ROLE_PERMISSIONS[UserRole.SUPPORT_MANAGER]
    assert Permission.EXPORT_TICKETS not in ROLE_PERMISSIONS[UserRole.SUPPORT_AGENT]
    manager_only = ROLE_PERMISSIONS[UserRole.SUPPORT_MANAGER] - ROLE_PERMISSIONS[UserRole.SUPPORT_AGENT]
    assert manager_only == {Permission.EXPORT_TICKETS}


@pytest.mark.parametrize("permission", list(Permission))
def test_user_with_unknown_role_has_no_permissions(permission: Permission) -> None:
    user = User(organization_id=1, email="x@test.example", password_hash="x", display_name="X")
    user.role = "unknown_role"  # type: ignore[assignment]
    assert not has_permission(user, permission)
    with pytest.raises(PermissionDeniedError):
        ensure_permission(user, permission)


def test_ensure_same_organization(db: Session) -> None:
    user = user_by_email(db, ORG_A_AGENT)
    ensure_same_organization(user, user.organization_id)
    with pytest.raises(NotFoundError):
        ensure_same_organization(user, organization_id(db, "Birch Outfitters"), "Ticket")


def test_database_rejects_cross_organization_assignment(db: Session) -> None:
    org_a_ticket = (
        db.query(Ticket).filter(Ticket.organization_id == organization_id(db, "Alder Labs")).first()
    )
    assert org_a_ticket is not None
    org_a_ticket.assigned_user_id = user_by_email(db, ORG_B_AGENT).id
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_database_rejects_invalid_status(db: Session) -> None:
    from sqlalchemy import text

    with pytest.raises(IntegrityError):
        db.execute(text("UPDATE tickets SET status = 'closed' WHERE id = 1"))
        db.commit()
    db.rollback()
