"""Reusable role- and organization-based authorization rules.

Authorization decisions are always based on the authenticated user loaded from
the server-side session, never on role or organization values sent by the client.
"""

from enum import StrEnum

from app.errors import NotFoundError, PermissionDeniedError
from app.models import User, UserRole


class Permission(StrEnum):
    VIEW_TICKETS = "tickets:view"
    CREATE_TICKETS = "tickets:create"
    UPDATE_TICKETS = "tickets:update"
    VIEW_NOTES = "notes:view"
    CREATE_NOTES = "notes:create"
    VIEW_ORGANIZATION_USERS = "organization_users:view"
    EXPORT_TICKETS = "tickets:export"


_STANDARD_SUPPORT_PERMISSIONS = frozenset(
    {
        Permission.VIEW_TICKETS,
        Permission.CREATE_TICKETS,
        Permission.UPDATE_TICKETS,
        Permission.VIEW_NOTES,
        Permission.CREATE_NOTES,
        Permission.VIEW_ORGANIZATION_USERS,
    }
)

# Support managers and support agents share the standard ticket permissions.
# Only support managers may export the organization's tickets as CSV.
ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.SUPPORT_MANAGER: _STANDARD_SUPPORT_PERMISSIONS | {Permission.EXPORT_TICKETS},
    UserRole.SUPPORT_AGENT: _STANDARD_SUPPORT_PERMISSIONS,
}


def permissions_for(user: User) -> frozenset[Permission]:
    return ROLE_PERMISSIONS.get(user.role, frozenset())


def has_permission(user: User, permission: Permission) -> bool:
    return permission in permissions_for(user)


def ensure_permission(user: User, permission: Permission) -> None:
    if not has_permission(user, permission):
        raise PermissionDeniedError()


def ensure_same_organization(user: User, organization_id: int, resource_name: str = "Resource") -> None:
    """Deny access to resources owned by another organization.

    Responds as "not found" so that the existence of other organizations'
    resources is not disclosed.
    """
    if user.organization_id != organization_id:
        raise NotFoundError(f"{resource_name} not found.")
