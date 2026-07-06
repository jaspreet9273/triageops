from sqlalchemy.orm import Session

from app.models.schemas import SpecialistResult, TriageResult
from app.models.ticket import Ticket, TicketCategory, TicketPriority, TicketStatus
from app.services import orchestrator, specialist_agents, triage_agent


def make_ticket(db: Session) -> Ticket:
    ticket = Ticket(
        customer_id="cust_1",
        subject="App crashes on login",
        body="It crashes every time I log in",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def patch_llm_dispatch(mocker, triage_result: TriageResult, specialist_result: SpecialistResult | None):
    def fake_generate_structured(prompt: str, schema: type) -> object:
        if schema is TriageResult:
            return triage_result
        if schema is SpecialistResult:
            assert specialist_result is not None, "specialist should not have been called"
            return specialist_result
        raise AssertionError(f"Unexpected schema requested: {schema}")

    mocker.patch.object(
        triage_agent.llm_client, "generate_structured", side_effect=fake_generate_structured
    )


def test_process_ticket_resolves_when_specialist_is_confident(
    db_session: Session, mocker
) -> None:
    ticket = make_ticket(db_session)

    triage_result = TriageResult(
        category=TicketCategory.TECHNICAL,
        priority=TicketPriority.HIGH,
        sentiment="frustrated",
        confidence=0.9,
        reasoning="Reproducible crash on login",
        suggested_team="backend",
    )
    specialist_result = SpecialistResult(
        suggested_response="Please clear the app cache and try again.",
        confidence=0.9,
        reasoning="Known fix for this crash pattern",
        needs_escalation=False,
    )
    patch_llm_dispatch(mocker, triage_result, specialist_result)

    result = orchestrator.process_ticket(db_session, ticket)

    assert result.status == TicketStatus.RESOLVED
    assert len(result.decisions) == 1
    assert len(result.specialist_decisions) == 1


def test_process_ticket_escalates_when_specialist_flags_it(
    db_session: Session, mocker
) -> None:
    ticket = make_ticket(db_session)

    triage_result = TriageResult(
        category=TicketCategory.TECHNICAL,
        priority=TicketPriority.HIGH,
        sentiment="frustrated",
        confidence=0.9,
        reasoning="Reproducible crash on login",
        suggested_team="backend",
    )
    specialist_result = SpecialistResult(
        suggested_response="This needs backend investigation.",
        confidence=0.9,
        reasoning="Requires production log access",
        needs_escalation=True,
    )
    patch_llm_dispatch(mocker, triage_result, specialist_result)

    result = orchestrator.process_ticket(db_session, ticket)

    assert result.status == TicketStatus.ESCALATED


def test_process_ticket_skips_specialist_when_triage_already_escalates(
    db_session: Session, mocker
) -> None:
    ticket = make_ticket(db_session)

    triage_result = TriageResult(
        category=TicketCategory.TECHNICAL,
        priority=TicketPriority.CRITICAL,
        sentiment="angry",
        confidence=0.9,
        reasoning="Extended outage impacting customers",
        suggested_team="backend",
    )
    patch_llm_dispatch(mocker, triage_result, specialist_result=None)
    specialist_spy = mocker.patch.object(specialist_agents, "run_specialist")

    result = orchestrator.process_ticket(db_session, ticket)

    assert result.status == TicketStatus.ESCALATED
    specialist_spy.assert_not_called()
