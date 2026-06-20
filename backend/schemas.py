from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ─────────────────────────────────────────────
# USER SCHEMAS
# ─────────────────────────────────────────────
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    building: Optional[str] = None  # "What are you building?" — first project seed


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    plan: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


# ─────────────────────────────────────────────
# PROJECT SCHEMAS
# ─────────────────────────────────────────────
class ProjectCreate(BaseModel):
    name: str
    vision: Optional[str] = None
    target_user: Optional[str] = None
    tech_stack: Optional[str] = None
    stage: Optional[str] = "idea"


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    vision: Optional[str] = None
    target_user: Optional[str] = None
    tech_stack: Optional[str] = None
    stage: Optional[str] = None
    progress: Optional[int] = None
    health_score: Optional[int] = None
    revenue: Optional[float] = None
    last_summary: Optional[str] = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    vision: Optional[str]
    target_user: Optional[str]
    tech_stack: Optional[str]
    stage: str
    progress: int
    health_score: int
    revenue: float
    last_summary: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# DECISION SCHEMAS
# ─────────────────────────────────────────────
class DecisionCreate(BaseModel):
    decision: str
    reason: Optional[str] = None
    verdict: Optional[str] = None  # build / kill / later
    project_id: int


class DecisionResponse(BaseModel):
    id: int
    decision: str
    reason: Optional[str]
    verdict: Optional[str]
    project_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# TASK SCHEMAS
# ─────────────────────────────────────────────
class TaskCreate(BaseModel):
    title: str
    category: Optional[str] = "backend"  # backend / frontend / marketing
    project_id: int


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    completed: Optional[int] = None


class TaskResponse(BaseModel):
    id: int
    title: str
    category: Optional[str]
    completed: int
    project_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# RED FLAG SCHEMAS
# ─────────────────────────────────────────────
class RedFlagCreate(BaseModel):
    warning: str
    severity: Optional[str] = "medium"
    project_id: int


class RedFlagResponse(BaseModel):
    id: int
    warning: str
    severity: str
    project_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# IDEA SCHEMAS
# ─────────────────────────────────────────────
class IdeaCreate(BaseModel):
    title: str
    description: Optional[str] = None
    project_id: int


class IdeaResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    project_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# AI CONVERSATION SCHEMAS
# ─────────────────────────────────────────────
class AIMessage(BaseModel):
    message: str
    mode: Optional[str] = "hype"  # hype / brutal
    project_id: Optional[int] = None


class AIResponse(BaseModel):
    reply: str
    mode: str


class ConversationResponse(BaseModel):
    id: int
    role: str
    content: str
    mode: str
    project_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# AI BRAIN — SPECIAL MODES
# ─────────────────────────────────────────────
class IdeaValidator(BaseModel):
    idea: str


class FeatureDecider(BaseModel):
    feature: str
    project_context: Optional[str] = None


class ExecutionGenerator(BaseModel):
    vision: str


class CompetitorKiller(BaseModel):
    competitor_url: str
    your_product: Optional[str] = None