from pydantic import BaseModel

from app.models.ticket import TicketCategory, TicketPriority


class GoldenTicket(BaseModel):
    id: str
    subject: str
    body: str
    expected_category: TicketCategory | None
    acceptable_priorities: list[TicketPriority]
    expected_escalation: bool | None = None


class TicketEvalResult(BaseModel):
    golden_id: str
    actual_category: TicketCategory
    actual_priority: TicketPriority
    actual_escalated: bool
    actual_confidence: float
    suggested_response: str | None = None

    category_correct: bool | None = None
    priority_acceptable: bool
    escalation_correct: bool | None = None
    response_has_placeholder: bool = False


class EvalReport(BaseModel):
    total_tickets: int
    category_accuracy: float | None
    priority_accuracy: float
    escalation_accuracy: float | None
    placeholder_leak_rate: float
    results: list[TicketEvalResult]
