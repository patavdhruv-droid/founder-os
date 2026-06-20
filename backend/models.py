from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


# ─────────────────────────────────────────────
# USER TABLE
# ─────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    plan = Column(String, default="free")  # free / pro / lifetime
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    projects = relationship("Project", back_populates="owner", cascade="all, delete")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete")


# ─────────────────────────────────────────────
# PROJECT TABLE
# ─────────────────────────────────────────────
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    vision = Column(Text)
    target_user = Column(String)
    tech_stack = Column(String)
    stage = Column(String, default="idea")  # idea / building / live / scaling
    progress = Column(Integer, default=0)   # 0-100
    health_score = Column(Integer, default=50)  # 0-100
    revenue = Column(Float, default=0.0)
    last_summary = Column(Text)

    owner_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="projects")
    decisions = relationship("Decision", back_populates="project", cascade="all, delete")
    tasks = relationship("Task", back_populates="project", cascade="all, delete")
    red_flags = relationship("RedFlag", back_populates="project", cascade="all, delete")
    ideas = relationship("Idea", back_populates="project", cascade="all, delete")


# ─────────────────────────────────────────────
# DECISION LOG — Permanent founder memory
# ─────────────────────────────────────────────
class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    decision = Column(Text, nullable=False)
    reason = Column(Text)
    verdict = Column(String)  # build / kill / later
    project_id = Column(Integer, ForeignKey("projects.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="decisions")


# ─────────────────────────────────────────────
# TASKS — Execution roadmap
# ─────────────────────────────────────────────
class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String)  # backend / frontend / marketing
    completed = Column(Integer, default=0)  # 0 = pending, 1 = done
    project_id = Column(Integer, ForeignKey("projects.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="tasks")


# ─────────────────────────────────────────────
# RED FLAGS — AI warnings
# ─────────────────────────────────────────────
class RedFlag(Base):
    __tablename__ = "red_flags"

    id = Column(Integer, primary_key=True, index=True)
    warning = Column(Text, nullable=False)
    severity = Column(String, default="medium")  # low / medium / high
    project_id = Column(Integer, ForeignKey("projects.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="red_flags")


# ─────────────────────────────────────────────
# IDEA VAULT — Features not yet built
# ─────────────────────────────────────────────
class Idea(Base):
    __tablename__ = "ideas"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    project_id = Column(Integer, ForeignKey("projects.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="ideas")


# ─────────────────────────────────────────────
# AI CONVERSATION HISTORY — Persistent memory
# ─────────────────────────────────────────────
class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String, nullable=False)  # user / assistant
    content = Column(Text, nullable=False)
    mode = Column(String, default="hype")  # hype / brutal
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="conversations")