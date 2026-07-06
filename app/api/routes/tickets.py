import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.schemas import TicketCreate, TicketRead
from app.models.ticket import Ticket
from app.services.orchestrator import process_ticket

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketRead, status_code=201)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> Ticket:
    ticket = Ticket(
        customer_id=payload.customer_id,
        subject=payload.subject,
        body=payload.body,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    process_ticket(db, ticket)
    db.refresh(ticket)

    return ticket


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: uuid.UUID, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.get("", response_model=list[TicketRead])
def list_tickets(db: Session = Depends(get_db)) -> list[Ticket]:
    return list(db.query(Ticket).order_by(Ticket.created_at.desc()).all())
