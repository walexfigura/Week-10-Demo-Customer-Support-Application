"""FastAPI dependencies for authentication and permission checks."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.authorization import Permission, ensure_permission
from app.auth.sessions import resolve_session
from app.configuration import Settings
from app.database import get_db
from app.errors import AuthenticationError
from app.models import User, UserSession

_bearer_scheme = HTTPBearer(auto_error=False)

DatabaseSession = Annotated[Session, Depends(get_db)]


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


@dataclass(frozen=True)
class AuthenticatedContext:
    user: User
    session: UserSession


def get_authenticated_context(
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_app_settings)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> AuthenticatedContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError()
    session = resolve_session(db, credentials.credentials, settings)
    return AuthenticatedContext(user=session.user, session=session)


def get_current_user(
    context: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
) -> User:
    return context.user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_permission(permission: Permission) -> Callable[[User], User]:
    """Dependency factory: resolves the current user and enforces a permission."""

    def dependency(user: CurrentUser) -> User:
        ensure_permission(user, permission)
        return user

    return dependency
