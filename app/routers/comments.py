from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_ticket_access
from app.models import Ticket, TicketComment, User, UserRole
from app.schemas import CommentCreate, CommentRead


router = APIRouter(tags=["comments"])


def _ticket_or_404(ticket_id: int, db: Session) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


@router.post("/tickets/{ticket_id}/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
def create_comment(
    ticket_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _ticket_or_404(ticket_id, db)
    require_ticket_access(ticket, current_user)
    comment = TicketComment(ticket_id=ticket_id, author_id=current_user.id, text=data.text)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/tickets/{ticket_id}/comments", response_model=list[CommentRead])
def list_comments(
    ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    ticket = _ticket_or_404(ticket_id, db)
    require_ticket_access(ticket, current_user)
    return db.query(TicketComment).filter(TicketComment.ticket_id == ticket_id).order_by(TicketComment.id).all()


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    comment = db.get(TicketComment, comment_id)
    if comment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if current_user.role != UserRole.admin and comment.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Comment delete forbidden")
    db.delete(comment)
    db.commit()
