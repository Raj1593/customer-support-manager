"""FastAPI application for the Customer Support Ticket Management System."""
import logging
from collections import Counter

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.database import create_tables, get_db
from backend.model import Ticket
from backend.schemas import TicketCreate, TicketDelete, TicketRead, TicketUpdate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Customer Support Ticket Management System",
    description="REST API for managing customer support tickets",
    version="1.0.0",
)


@app.on_event("startup")
def on_startup() -> None:
    create_tables()


@app.get("/", tags=["Health"])
def home() -> dict[str, str]:
    return {"message": "Welcome to the Customer Support Ticket Management API"}


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/tickets", response_model=TicketRead, status_code=status.HTTP_201_CREATED, tags=["Tickets"])
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> Ticket:
    ticket = Ticket(**payload.model_dump())
    try:
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
        return ticket
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database error while creating ticket")
        raise HTTPException(status_code=500, detail="The ticket could not be saved.") from exc


@app.get("/tickets", response_model=list[TicketRead], tags=["Tickets"])
def get_tickets(
    search: str | None = Query(default=None, max_length=200),
    priority: str | None = Query(default=None),
    ticket_status: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[Ticket]:
    statement = select(Ticket).order_by(Ticket.created_at.desc(), Ticket.id.desc())
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where((Ticket.customer_name.ilike(term)) | (Ticket.subject.ilike(term)))
    if priority:
        statement = statement.where(Ticket.priority == priority)
    if ticket_status:
        statement = statement.where(Ticket.status == ticket_status)
    return list(db.scalars(statement).all())


@app.get("/tickets/stats/summary", tags=["Tickets"])
def ticket_stats(db: Session = Depends(get_db)) -> dict[str, int]:
    rows = db.execute(select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)).all()
    priority_rows = db.execute(select(Ticket.priority, func.count(Ticket.id)).group_by(Ticket.priority)).all()
    status_counts = Counter({name: count for name, count in rows})
    priority_counts = Counter({name: count for name, count in priority_rows})
    total = sum(status_counts.values())
    return {
        "total": total,
        "open": status_counts.get("Open", 0),
        "in_progress": status_counts.get("In Progress", 0),
        "resolved": status_counts.get("Resolved", 0),
        "high_priority": priority_counts.get("High", 0) + priority_counts.get("Critical", 0),
    }


@app.get("/tickets/{ticket_id}", response_model=TicketRead, tags=["Tickets"])
def get_ticket(ticket_id: int, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    return ticket


@app.put("/tickets/{ticket_id}", response_model=TicketRead, tags=["Tickets"])
def update_ticket(ticket_id: int, payload: TicketUpdate, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Provide at least one field to update.")
    for field, value in changes.items():
        setattr(ticket, field, value)
    try:
        db.commit()
        db.refresh(ticket)
        return ticket
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database error while updating ticket %s", ticket_id)
        raise HTTPException(status_code=500, detail="The ticket could not be updated.") from exc


@app.delete("/tickets/{ticket_id}", response_model=TicketDelete, tags=["Tickets"])
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)) -> TicketDelete:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    try:
        db.delete(ticket)
        db.commit()
        return TicketDelete(message="Ticket deleted successfully.", ticket_id=ticket_id)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database error while deleting ticket %s", ticket_id)
        raise HTTPException(status_code=500, detail="The ticket could not be deleted.") from exc
