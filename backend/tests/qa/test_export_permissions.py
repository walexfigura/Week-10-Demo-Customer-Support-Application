"""TC-01 (AC-01): the export permission is mapped to support managers only."""

from types import SimpleNamespace

from app.auth.authorization import ROLE_PERMISSIONS, Permission, has_permission, permissions_for
from app.models import UserRole

BASELINE_PERMISSIONS = frozenset(
    {
        "tickets:view",
        "tickets:create",
        "tickets:update",
        "notes:view",
        "notes:create",
        "organization_users:view",
    }
)


def _user(role: object) -> SimpleNamespace:
    return SimpleNamespace(role=role)


def test_export_permission_value() -> None:
    assert Permission.EXPORT_TICKETS == "tickets:export"
    assert Permission("tickets:export") is Permission.EXPORT_TICKETS


def test_manager_has_export_permission() -> None:
    manager = _user(UserRole.SUPPORT_MANAGER)
    assert Permission.EXPORT_TICKETS in permissions_for(manager)  # type: ignore[arg-type]
    assert has_permission(manager, Permission.EXPORT_TICKETS)  # type: ignore[arg-type]
    assert Permission.EXPORT_TICKETS in ROLE_PERMISSIONS[UserRole.SUPPORT_MANAGER]


def test_manager_keeps_baseline_permissions() -> None:
    manager_permissions = {str(p) for p in permissions_for(_user(UserRole.SUPPORT_MANAGER))}  # type: ignore[arg-type]
    assert manager_permissions == BASELINE_PERMISSIONS | {"tickets:export"}


def test_agent_does_not_have_export_permission() -> None:
    agent = _user(UserRole.SUPPORT_AGENT)
    assert Permission.EXPORT_TICKETS not in permissions_for(agent)  # type: ignore[arg-type]
    assert not has_permission(agent, Permission.EXPORT_TICKETS)  # type: ignore[arg-type]


def test_agent_permissions_are_exactly_the_baseline() -> None:
    agent_permissions = permissions_for(_user(UserRole.SUPPORT_AGENT))  # type: ignore[arg-type]
    assert len(agent_permissions) == 6
    assert {str(p) for p in agent_permissions} == BASELINE_PERMISSIONS


def test_unknown_role_gets_empty_frozenset() -> None:
    permissions = permissions_for(_user("support_superuser"))  # type: ignore[arg-type]
    assert permissions == frozenset()
    assert isinstance(permissions, frozenset)
    assert Permission.EXPORT_TICKETS not in permissions


def test_only_manager_role_maps_to_export() -> None:
    roles_with_export = {
        role for role, perms in ROLE_PERMISSIONS.items() if Permission.EXPORT_TICKETS in perms
    }
    assert roles_with_export == {UserRole.SUPPORT_MANAGER}
