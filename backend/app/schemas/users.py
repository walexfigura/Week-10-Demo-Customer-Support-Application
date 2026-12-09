from app.models import UserRole
from app.schemas.common import ResponseModel


class OrganizationSummary(ResponseModel):
    id: int
    name: str


class UserSummary(ResponseModel):
    id: int
    display_name: str
    email: str
    role: UserRole


class CurrentUserResponse(UserSummary):
    organization: OrganizationSummary
