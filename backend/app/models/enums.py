from enum import StrEnum


class UserRole(StrEnum):
    SUPPORT_MANAGER = "support_manager"
    SUPPORT_AGENT = "support_agent"


class TicketStatus(StrEnum):
    OPEN = "open"
    PENDING = "pending"
    RESOLVED = "resolved"
