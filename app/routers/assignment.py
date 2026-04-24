import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Ticket, User, UserRole
from app.schemas import AssignmentResult
from app.services.assignment import assign_best_agent
from app.services.telegram import TelegramNotificationError, send_ticket_assigned_message


router = APIRouter(tags=["assignment"])
logger = logging.getLogger(__name__)


@router.post("/tickets/{ticket_id}/auto-assign", response_model=AssignmentResult)
def auto_assign_ticket(
    ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can auto-assign tickets")
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    result = assign_best_agent(db, ticket)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No suitable agent found")
    agent = db.get(User, result["assigned_agent_id"])
    try:
        result["telegram_notification_sent"] = send_ticket_assigned_message(
            agent=agent,
            ticket=ticket,
            category_name=ticket.category.name if ticket.category else None,
        )
    except TelegramNotificationError:
        result["telegram_notification_sent"] = False
        logger.warning("Telegram notification failed", exc_info=True)
    return result
