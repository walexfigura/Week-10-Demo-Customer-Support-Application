from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.auth.sessions import authenticate_user, create_session, revoke_session
from app.configuration import Settings
from app.dependencies.auth import (
    AuthenticatedContext,
    CurrentUser,
    DatabaseSession,
    get_app_settings,
    get_authenticated_context,
)
from app.schemas.auth import LoginRequest, LoginResponse
from app.schemas.users import CurrentUserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> LoginResponse:
    user = authenticate_user(db, payload.email, payload.password)
    issued = create_session(db, user, settings)
    return LoginResponse(
        access_token=issued.token,
        expires_at=issued.expires_at,
        user=CurrentUserResponse.model_validate(issued.user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    db: DatabaseSession,
    context: Annotated[AuthenticatedContext, Depends(get_authenticated_context)],
) -> Response:
    revoke_session(db, context.session)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=CurrentUserResponse)
def me(user: CurrentUser) -> CurrentUserResponse:
    return CurrentUserResponse.model_validate(user)
