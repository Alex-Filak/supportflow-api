from sqlalchemy.orm import Session

from app.models import AgentSkill, Ticket, TicketPriority, TicketStatus, User, UserRole


PRIORITY_BONUS = {
    TicketPriority.low: 1,
    TicketPriority.medium: 3,
    TicketPriority.high: 5,
    TicketPriority.critical: 8,
}

ACTIVE_STATUSES = (TicketStatus.open, TicketStatus.in_progress)
URGENT_PRIORITIES = (TicketPriority.high, TicketPriority.critical)


def score_agent(db: Session, ticket: Ticket, skill: AgentSkill) -> dict:
    active_tickets = (
        db.query(Ticket)
        .filter(Ticket.assigned_agent_id == skill.agent_id, Ticket.status.in_(ACTIVE_STATUSES))
        .count()
    )
    urgent_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.assigned_agent_id == skill.agent_id,
            Ticket.status.in_(ACTIVE_STATUSES),
            Ticket.priority.in_(URGENT_PRIORITIES),
        )
        .count()
    )
    priority_bonus = PRIORITY_BONUS[ticket.priority]
    complexity_penalty = max(0, ticket.complexity - skill.skill_level) * 4
    score = skill.skill_level * 10 - active_tickets * 2 - urgent_tickets * 3 + priority_bonus - complexity_penalty
    return {
        "agent_id": skill.agent_id,
        "score": score,
        "details": {
            "skill_level": skill.skill_level,
            "active_tickets": active_tickets,
            "urgent_tickets": urgent_tickets,
            "priority_bonus": priority_bonus,
            "complexity_penalty": complexity_penalty,
        },
    }


def assign_best_agent(db: Session, ticket: Ticket) -> dict | None:
    skills = (
        db.query(AgentSkill)
        .join(User, AgentSkill.agent_id == User.id)
        .filter(AgentSkill.category_id == ticket.category_id, User.role == UserRole.support_agent, User.is_active.is_(True))
        .all()
    )
    if not skills:
        return None

    scored = [score_agent(db, ticket, skill) for skill in skills]
    best = max(scored, key=lambda item: (item["score"], item["details"]["skill_level"], -item["agent_id"]))
    agent = db.get(User, best["agent_id"])
    ticket.assigned_agent_id = agent.id
    ticket.status = TicketStatus.in_progress
    db.commit()
    db.refresh(ticket)
    return {
        "ticket_id": ticket.id,
        "assigned_agent_id": agent.id,
        "assigned_agent_email": agent.email,
        "score": best["score"],
        "details": best["details"],
    }
