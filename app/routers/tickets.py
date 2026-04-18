from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_ticket_access
from app.models import Category, Ticket, TicketPriority, TicketStatus, User, UserRole
from app.schemas import TicketCreate, TicketRead, TicketUpdate


router = APIRouter(prefix="/tickets", tags=["tickets"])

SORT_FIELDS = {
    "id": Ticket.id,
    "created_at": Ticket.created_at,
    "updated_at": Ticket.updated_at,
    "priority": Ticket.priority,
    "status": Ticket.status,
    "complexity": Ticket.complexity,
}


def _get_ticket_or_404(ticket_id: int, db: Session) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


def _validate_category(category_id: int, db: Session) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")


def _validate_agent(agent_id: int | None, db: Session) -> None:
    if agent_id is None:
        return
    agent = db.get(User, agent_id)
    if agent is None or agent.role != UserRole.support_agent:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assigned user is not a support agent")


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(
    data: TicketCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if current_user.role not in {UserRole.client, UserRole.admin}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only clients or admins can create tickets")
    _validate_category(data.category_id, db)
    ticket = Ticket(**data.model_dump(), client_id=current_user.id)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("", response_model=list[TicketRead])
def list_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority: TicketPriority | None = None,
    category_id: int | None = None,
    assigned_agent_id: int | None = None,
    sort_by: str = "id",
    sort_order: str = "asc",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Ticket)
    if current_user.role == UserRole.client:
        query = query.filter(Ticket.client_id == current_user.id)
    elif current_user.role == UserRole.support_agent:
        query = query.filter(Ticket.assigned_agent_id == current_user.id)

    if status_filter is not None:
        query = query.filter(Ticket.status == status_filter)
    if priority is not None:
        query = query.filter(Ticket.priority == priority)
    if category_id is not None:
        query = query.filter(Ticket.category_id == category_id)
    if assigned_agent_id is not None:
        query = query.filter(Ticket.assigned_agent_id == assigned_agent_id)

    sort_column = SORT_FIELDS.get(sort_by)
    if sort_column is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sort_by field")
    if sort_order not in {"asc", "desc"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sort_order")
    sort_column = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return query.order_by(sort_column).all()


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_ticket_or_404(ticket_id, db)
    require_ticket_access(ticket, current_user)
    return ticket


@router.patch("/{ticket_id}", response_model=TicketRead)
def update_ticket(
    ticket_id: int,
    data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_or_404(ticket_id, db)
    require_ticket_access(ticket, current_user)
    updates = data.model_dump(exclude_unset=True)
    if current_user.role == UserRole.client:
        forbidden = {"status", "assigned_agent_id"} & updates.keys()
        if forbidden or ticket.client_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ticket update forbidden")
    if current_user.role == UserRole.support_agent:
        allowed = {"status"}
        if set(updates) - allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Agents can only update status")
    if "category_id" in updates:
        _validate_category(updates["category_id"], db)
    if "assigned_agent_id" in updates:
        if current_user.role != UserRole.admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can assign tickets")
        _validate_agent(updates["assigned_agent_id"], db)
    for field, value in updates.items():
        setattr(ticket, field, value)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    ticket = _get_ticket_or_404(ticket_id, db)
    if current_user.role != UserRole.admin and ticket.client_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ticket delete forbidden")
    db.delete(ticket)
    db.commit()
