from datetime import datetime

from app.schemas.common import NoteText, RequestModel, ResponseModel
from app.schemas.users import UserSummary


class NoteCreate(RequestModel):
    content: NoteText


class NoteResponse(ResponseModel):
    id: int
    ticket_id: int
    content: str
    author: UserSummary
    created_at: datetime
