from datetime import datetime

from pydantic import model_validator

from app.models import TicketStatus
from app.schemas.common import (
    DescriptionText,
    EmailAddress,
    PersonName,
    RequestModel,
    ResponseModel,
    SubjectText,
)
from app.schemas.users import UserSummary


class TicketCreate(RequestModel):
    subject: SubjectText
    description: DescriptionText
    customer_name: PersonName
    customer_email: EmailAddress
    status: TicketStatus = TicketStatus.OPEN
    assigned_user_id: int | None = None


class TicketUpdate(RequestModel):
    """Partial update. Only fields present in the request body are changed.

    Sending ``"assigned_user_id": null`` explicitly removes the assignment.
    """

    subject: SubjectText | None = None
    description: DescriptionText | None = None
    customer_name: PersonName | None = None
    customer_email: EmailAddress | None = None
    status: TicketStatus | None = None
    assigned_user_id: int | None = None

    @model_validator(mode="after")
    def _validate_fields(self) -> "TicketUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        for field in ("subject", "description", "customer_name", "customer_email", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class TicketSummary(ResponseModel):
    id: int
    subject: str
    status: TicketStatus
    customer_name: str
    assigned_user: UserSummary | None
    created_at: datetime
    updated_at: datetime


class TicketDetail(TicketSummary):
    organization_id: int
    description: str
    customer_email: str
