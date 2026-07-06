import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


def enum_column(enum_class: type[enum.Enum], **kwargs: object) -> Enum:
    return Enum(
        enum_class,
        values_callable=lambda obj: [member.value for member in obj],
        **kwargs,
    )


class TicketStatus(str, enum.Enum):
    RECEIVED = "received"
    TRIAGED = "triaged"
    IN_SPECIALIST_REVIEW = "in_specialist_review"
    ESCALATED = "escalated"
    RESOLVED = "resolved"


class TicketCategory(str, enum.Enum):
    TECHNICAL = "technical"
    BILLING = "billing"
    ACCOUNT = "account"
    GENERAL = "general"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[str] = mapped_column(String(128))
    subject: Mapped[str] = mapped_column(String(512))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(
        enum_column(TicketStatus, name="ticketstatus"), default=TicketStatus.RECEIVED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    decisions: Mapped[list["TriageDecision"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )
    specialist_decisions: Mapped[list["SpecialistDecision"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )


class TriageDecision(Base):
    __tablename__ = "triage_decisions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"))
    agent_name: Mapped[str] = mapped_column(String(64))
    category: Mapped[TicketCategory] = mapped_column(enum_column(TicketCategory, name="ticketcategory"))
    priority: Mapped[TicketPriority] = mapped_column(enum_column(TicketPriority, name="ticketpriority"))
    sentiment: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[str] = mapped_column(Text)
    suggested_team: Mapped[str] = mapped_column(String(64))
    escalated: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    ticket: Mapped["Ticket"] = relationship(back_populates="decisions")


class SpecialistDecision(Base):
    __tablename__ = "specialist_decisions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"))
    agent_name: Mapped[str] = mapped_column(String(64))
    team: Mapped[str] = mapped_column(String(64))
    suggested_response: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[str] = mapped_column(Text)
    needs_escalation: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    ticket: Mapped["Ticket"] = relationship(back_populates="specialist_decisions")
