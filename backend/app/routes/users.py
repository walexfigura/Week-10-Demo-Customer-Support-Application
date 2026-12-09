from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.authorization import Permission
from app.dependencies.auth import DatabaseSession, require_permission
from app.models import User
from app.schemas.users import UserSummary
from app.services.user_service import get_organization_users

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserSummary])
def list_organization_users(
    db: DatabaseSession,
    user: Annotated[User, Depends(require_permission(Permission.VIEW_ORGANIZATION_USERS))],
) -> list[User]:
    """Users in the current user's organization (used for ticket assignment)."""
    return get_organization_users(db, organization_id=user.organization_id)
