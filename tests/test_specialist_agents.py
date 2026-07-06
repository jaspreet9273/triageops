from sqlalchemy.orm import Session

from app.models.schemas import SpecialistResult
from app.models.ticket import Ticket, TicketCategory, TicketPriority, TriageDecision
from app.services import specialist_agents


def make_ticket_and_triage_decision(db: Session) -> tuple[Ticket, TriageDecision]:
    ticket = Ticket(
        customer_id="cust_1",
        subject="App crashes on login",
        body="It crashes every time I log in",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    triage_decision = TriageDecision(
        ticket_id=ticket.id,
        agent_name="triage_agent_v1",
        category=TicketCategory.TECHNICAL,
        priority=TicketPriority.HIGH,
        sentiment="frustrated",
        confidence=0.9,
        reasoning="Reproducible crash on login",
        suggested_team="backend",
    )
    db.add(triage_decision)
    db.commit()
    db.refresh(triage_decision)

    return ticket, triage_decision


def test_run_specialist_persists_decision(db_session: Session, mocker) -> None:
    ticket, triage_decision = make_ticket_and_triage_decision(db_session)

    fake_result = SpecialistResult(
        suggested_response="Please try clearing the app cache and logging in again.",
        confidence=0.85,
        reasoning="Common fix for login crashes on iOS",
        needs_escalation=False,
    )
    mocker.patch.object(
        specialist_agents.llm_client, "generate_structured", return_value=fake_result
    )

    decision = specialist_agents.run_specialist(db_session, ticket, triage_decision)

    assert decision.team == "backend"
    assert decision.needs_escalation is False
    assert "cache" in decision.suggested_response


def test_run_specialist_escalates_on_low_confidence(db_session: Session, mocker) -> None:
    ticket, triage_decision = make_ticket_and_triage_decision(db_session)

    fake_result = SpecialistResult(
        suggested_response="I am not sure how to resolve this.",
        confidence=0.3,
        reasoning="Unfamiliar failure pattern",
        needs_escalation=False,
    )
    mocker.patch.object(
        specialist_agents.llm_client, "generate_structured", return_value=fake_result
    )

    decision = specialist_agents.run_specialist(db_session, ticket, triage_decision)

    assert decision.needs_escalation is True


def test_run_specialist_escalates_when_model_flags_it(db_session: Session, mocker) -> None:
    ticket, triage_decision = make_ticket_and_triage_decision(db_session)

    fake_result = SpecialistResult(
        suggested_response="This requires backend investigation.",
        confidence=0.9,
        reasoning="Requires access to production logs",
        needs_escalation=True,
    )
    mocker.patch.object(
        specialist_agents.llm_client, "generate_structured", return_value=fake_result
    )

    decision = specialist_agents.run_specialist(db_session, ticket, triage_decision)

    assert decision.needs_escalation is True


def test_run_specialist_escalates_on_placeholder_text_despite_high_confidence(
    db_session: Session, mocker
) -> None:
    ticket, triage_decision = make_ticket_and_triage_decision(db_session)

    fake_result = SpecialistResult(
        suggested_response="Best regards, [Your Name]. See [ticket link] for updates.",
        confidence=0.9,
        reasoning="Confident this addresses the issue",
        needs_escalation=False,
    )
    mocker.patch.object(
        specialist_agents.llm_client, "generate_structured", return_value=fake_result
    )

    decision = specialist_agents.run_specialist(db_session, ticket, triage_decision)

    assert decision.needs_escalation is True
