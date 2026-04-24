from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import AgentSkill, Category, User, UserRole
from app.schemas import AgentSkillCreate, AgentSkillRead, AgentSkillUpdate


router = APIRouter(tags=["skills"])


def _require_agent(agent_id: int, db: Session) -> User:
    agent = db.get(User, agent_id)
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    if agent.role != UserRole.support_agent:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is not a support agent")
    return agent


def _require_category(category_id: int, db: Session) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")


@router.post("/agents/{agent_id}/skills", response_model=AgentSkillRead, status_code=status.HTTP_201_CREATED)
def create_skill(
    agent_id: int,
    data: AgentSkillCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    _require_agent(agent_id, db)
    _require_category(data.category_id, db)
    skill = AgentSkill(agent_id=agent_id, category_id=data.category_id, skill_level=data.skill_level)
    db.add(skill)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Agent already has this skill") from exc
    db.refresh(skill)
    return skill


@router.get("/agents/{agent_id}/skills", response_model=list[AgentSkillRead])
def list_skills(agent_id: int, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    _require_agent(agent_id, db)
    return db.query(AgentSkill).filter(AgentSkill.agent_id == agent_id).order_by(AgentSkill.id).all()


@router.patch("/skills/{skill_id}", response_model=AgentSkillRead)
def update_skill(
    skill_id: int,
    data: AgentSkillUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    skill = db.get(AgentSkill, skill_id)
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    skill.skill_level = data.skill_level
    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(skill_id: int, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    skill = db.get(AgentSkill, skill_id)
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    db.delete(skill)
    db.commit()
