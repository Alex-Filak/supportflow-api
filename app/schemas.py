from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import TicketPriority, TicketStatus, UserRole


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=128)
    role: UserRole = UserRole.client
    telegram_chat_id: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    telegram_chat_id: str | None = None


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole
    is_active: bool
    telegram_chat_id: str | None
    created_at: datetime


class CategoryBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = None


class CategoryRead(CategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class TicketBase(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    priority: TicketPriority = TicketPriority.medium
    complexity: int = Field(ge=1, le=5)
    category_id: int


class TicketCreate(TicketBase):
    pass


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=5)
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    complexity: int | None = Field(default=None, ge=1, le=5)
    category_id: int | None = None
    assigned_agent_id: int | None = None


class TicketRead(TicketBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: TicketStatus
    client_id: int
    assigned_agent_id: int | None
    created_at: datetime
    updated_at: datetime


class CommentCreate(BaseModel):
    text: str = Field(min_length=1)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    text: str
    created_at: datetime


class AgentSkillCreate(BaseModel):
    category_id: int
    skill_level: int = Field(ge=1, le=5)


class AgentSkillUpdate(BaseModel):
    skill_level: int = Field(ge=1, le=5)


class AgentSkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: int
    category_id: int
    skill_level: int


class AssignmentResult(BaseModel):
    ticket_id: int
    assigned_agent_id: int
    assigned_agent_email: EmailStr
    score: int
    telegram_notification_sent: bool = False
    details: dict[str, Any]
