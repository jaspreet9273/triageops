from sqlalchemy.orm import Session

from app.models.schemas import TriageResult
from app.models.ticket import Ticket, TicketCategory, TicketPriority, TicketStatus
from app.services import triage_agent


def make_ticket(db: Session, subject: str = "App crashes on login", body: str = "It keeps crashing") -> Ticket:
    ticket = Ticket(customer_id="cust_1", subject=subject, body=body)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def test_run_triage_persists_decision_and_sets_status(db_session: Session, mocker) -> None:
    ticket = make_ticket(db_session)

    fake_result = TriageResult(
        category=TicketCategory.TECHNICAL,
        priority=TicketPriority.HIGH,
        sentiment="frustrated",
        confidence=0.9,
        reasoning="App crash reported with reproducible steps",
        suggested_team="backend",
    )
    mocker.patch.object(triage_agent.llm_client, "generate_structured", return_value=fake_result)

    decision = triage_agent.run_triage(db_session, ticket)

    assert decision.category == TicketCategory.TECHNICAL
    assert decision.priority == TicketPriority.HIGH
    assert decision.escalated is False
    assert ticket.status == TicketStatus.TRIAGED


def test_run_triage_escalates_on_low_confidence(db_session: Session, mocker) -> None:
    ticket = make_ticket(db_session, subject="Weird issue", body="Something is off but not sure what")

    fake_result = TriageResult(
        category=TicketCategory.GENERAL,
        priority=TicketPriority.LOW,
        sentiment="neutral",
        confidence=0.3,
        reasoning="Ambiguous ticket content",
        suggested_team="customer_success",
    )
    mocker.patch.object(triage_agent.llm_client, "generate_structured", return_value=fake_result)

    decision = triage_agent.run_triage(db_session, ticket)

    assert decision.escalated is True
    assert ticket.status == TicketStatus.ESCALATED


def test_run_triage_escalates_on_critical_priority_despite_high_confidence(db_session: Session, mocker) -> None:
    ticket = make_ticket(
        db_session,
        subject="This is unacceptable",
        body="Service has been down for 3 days, I am losing customers",
    )

    fake_result = TriageResult(
        category=TicketCategory.TECHNICAL,
        priority=TicketPriority.CRITICAL,
        sentiment="angry",
        confidence=0.9,
        reasoning="Extended outage impacting customer trust",
        suggested_team="backend",
    )
    mocker.patch.object(triage_agent.llm_client, "generate_structured", return_value=fake_result)

    decision = triage_agent.run_triage(db_session, ticket)

    assert decision.escalated is True
    assert ticket.status == TicketStatus.ESCALATED


def test_run_triage_escalates_on_security_sensitive_content_despite_high_confidence_and_non_critical_priority(
    db_session: Session, mocker
) -> None:
    ticket = make_ticket(
        db_session,
        subject="Someone else logged into my account",
        body="I got a notification about a login from a country I have never visited. I think my account has been compromised.",
    )

    fake_result = TriageResult(
        category=TicketCategory.ACCOUNT,
        priority=TicketPriority.HIGH,
        sentiment="worried",
        confidence=0.9,
        reasoning="Unauthorized login reported",
        suggested_team="account_management",
    )
    mocker.patch.object(triage_agent.llm_client, "generate_structured", return_value=fake_result)

    decision = triage_agent.run_triage(db_session, ticket)

    assert decision.escalated is True
    assert ticket.status == TicketStatus.ESCALATED
