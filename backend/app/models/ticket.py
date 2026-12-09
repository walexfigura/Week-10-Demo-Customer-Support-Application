from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, ForeignKeyConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, UTCDateTime, utc_now
from app.models.enums import TicketStatus

if TYPE_CHECKING:
    from app.models.note import InternalNote
    from app.models.organization import Organization
    from app.models.user import User


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        # An assigned user must belong to the same organization as the ticket.
        ForeignKeyConstraint(
            ["assigned_user_id", "organization_id"],
            ["users.id", "users.organization_id"],
            name="fk_tickets_assignee_same_organization",
        ),
        Index("ix_tickets_organization_status", "organization_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    subject: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_email: Mapped[str] = mapped_column(String(254))
    status: Mapped[TicketStatus] = mapped_column(
        Enum(
            TicketStatus,
            name="ticket_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda enum: [member.value for member in enum],
            length=32,
        ),
        default=TicketStatus.OPEN,
    )
    assigned_user_id: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)

    organization: Mapped["Organization"] = relationship()
    assigned_user: Mapped["User | None"] = relationship(
        primaryjoin="Ticket.assigned_user_id == User.id",
        foreign_keys=[assigned_user_id],
        viewonly=True,
        lazy="joined",
    )
    notes: Mapped[list["InternalNote"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="InternalNote.created_at",
    )
