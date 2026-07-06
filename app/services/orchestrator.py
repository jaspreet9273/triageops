import logging

from sqlalchemy.orm import Session

from app.models.ticket import Ticket, TicketStatus
from app.observability.logging_config import log_agent_step
from app.observability.tracing import get_tracer, traced_agent_step
from app.services import specialist_agents, triage_agent

logger = logging.getLogger("triageops.orchestrator")
tracer = get_tracer("triageops.orchestrator")


def process_ticket(db: Session, ticket: Ticket) -> Ticket:
    with traced_agent_step(tracer, "process_ticket", ticket_id=str(ticket.id)) as span:
        triage_decision = triage_agent.run_triage(db, ticket)

        if ticket.status == TicketStatus.ESCALATED:
            span.set_attribute("final_status", ticket.status.value)
            span.set_attribute("specialist_invoked", False)
            log_agent_step(
                logger,
                "pipeline finished, escalated at triage",
                ticket_id=str(ticket.id),
                final_status=ticket.status.value,
            )
            return ticket

        ticket.status = TicketStatus.IN_SPECIALIST_REVIEW
        db.add(ticket)
        db.commit()

        specialist_decision = specialist_agents.run_specialist(db, ticket, triage_decision)

        ticket.status = (
            TicketStatus.ESCALATED
            if specialist_decision.needs_escalation
            else TicketStatus.RESOLVED
        )
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        span.set_attribute("final_status", ticket.status.value)
        span.set_attribute("specialist_invoked", True)

    log_agent_step(
        logger,
        "pipeline finished",
        ticket_id=str(ticket.id),
        final_status=ticket.status.value,
    )

    return ticket
