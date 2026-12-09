from datetime import datetime
from typing import Annotated, Literal

from pydantic import StringConstraints

from app.schemas.common import RequestModel, ResponseModel
from app.schemas.users import CurrentUserResponse


class LoginRequest(RequestModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=254)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class LoginResponse(ResponseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: CurrentUserResponse
