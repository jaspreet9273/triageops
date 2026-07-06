import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.ticket import TicketCategory, TicketPriority, TicketStatus


class TicketCreate(BaseModel):
    customer_id: str = Field(min_length=1, max_length=128)
    subject: str = Field(min_length=1, max_length=512)
    body: str = Field(min_length=1)


class TriageResult(BaseModel):
    category: TicketCategory
    priority: TicketPriority
    sentiment: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    suggested_team: str


class TriageDecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_name: str
    category: TicketCategory
    priority: TicketPriority
    sentiment: str
    confidence: float
    reasoning: str
    suggested_team: str
    escalated: bool
    created_at: datetime


class SpecialistResult(BaseModel):
    suggested_response: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    needs_escalation: bool


class SpecialistDecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_name: str
    team: str
    suggested_response: str
    confidence: float
    reasoning: str
    needs_escalation: bool
    created_at: datetime


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: str
    subject: str
    body: str
    status: TicketStatus
    created_at: datetime
    decisions: list[TriageDecisionRead] = []
    specialist_decisions: list[SpecialistDecisionRead] = []
