from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import User, Project, Decision, Task, RedFlag, Idea
from schemas import (
    ProjectCreate, ProjectUpdate, ProjectResponse,
    DecisionCreate, DecisionResponse,
    TaskCreate, TaskUpdate, TaskResponse,
    RedFlagCreate, RedFlagResponse,
    IdeaCreate, IdeaResponse
)
from auth import get_current_user

router = APIRouter(prefix="/projects", tags=["Projects"])


# ─────────────────────────────────────────────
# PROJECT CRUD
# ─────────────────────────────────────────────
@router.post("/", response_model=ProjectResponse)
def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new project for the logged-in founder."""
    new_project = Project(
        **project_data.dict(),
        owner_id=current_user.id
    )
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return ProjectResponse.from_orm(new_project)


@router.get("/", response_model=List[ProjectResponse])
def get_all_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all projects owned by the logged-in founder."""
    projects = db.query(Project).filter(Project.owner_id == current_user.id).all()
    return [ProjectResponse.from_orm(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a single project by ID."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse.from_orm(project)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a project (any field)."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    update_data = project_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)

    db.commit()
    db.refresh(project)
    return ProjectResponse.from_orm(project)


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a project (cascade deletes all related data)."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    db.delete(project)
    db.commit()
    return {"message": "Project deleted successfully"}


# ─────────────────────────────────────────────
# DECISIONS
# ─────────────────────────────────────────────
@router.post("/decisions", response_model=DecisionResponse)
def create_decision(
    decision_data: DecisionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Log a permanent decision for a project."""
    # Verify project ownership
    project = db.query(Project).filter(
        Project.id == decision_data.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    new_decision = Decision(**decision_data.dict())
    db.add(new_decision)
    db.commit()
    db.refresh(new_decision)
    return DecisionResponse.from_orm(new_decision)


@router.get("/{project_id}/decisions", response_model=List[DecisionResponse])
def get_decisions(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all decisions for a project."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    decisions = db.query(Decision).filter(Decision.project_id == project_id).all()
    return [DecisionResponse.from_orm(d) for d in decisions]


# ─────────────────────────────────────────────
# TASKS
# ─────────────────────────────────────────────
@router.post("/tasks", response_model=TaskResponse)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a task to the execution roadmap."""
    project = db.query(Project).filter(
        Project.id == task_data.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    new_task = Task(**task_data.dict())
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return TaskResponse.from_orm(new_task)


@router.get("/{project_id}/tasks", response_model=List[TaskResponse])
def get_tasks(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all tasks for a project."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    tasks = db.query(Task).filter(Task.project_id == project_id).all()
    return [TaskResponse.from_orm(t) for t in tasks]


@router.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a task (mark complete, edit, etc.)."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Verify ownership via project
    project = db.query(Project).filter(
        Project.id == task.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=403, detail="Not authorized")

    update_data = task_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)
    return TaskResponse.from_orm(task)


@router.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project = db.query(Project).filter(
        Project.id == task.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(task)
    db.commit()
    return {"message": "Task deleted"}


# ─────────────────────────────────────────────
# RED FLAGS
# ─────────────────────────────────────────────
@router.post("/red-flags", response_model=RedFlagResponse)
def create_red_flag(
    flag_data: RedFlagCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Log a red flag warning for a project."""
    project = db.query(Project).filter(
        Project.id == flag_data.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    new_flag = RedFlag(**flag_data.dict())
    db.add(new_flag)
    db.commit()
    db.refresh(new_flag)
    return RedFlagResponse.from_orm(new_flag)


@router.get("/{project_id}/red-flags", response_model=List[RedFlagResponse])
def get_red_flags(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all red flags for a project."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    flags = db.query(RedFlag).filter(RedFlag.project_id == project_id).all()
    return [RedFlagResponse.from_orm(f) for f in flags]


# ─────────────────────────────────────────────
# IDEAS (Idea Vault)
# ─────────────────────────────────────────────
@router.post("/ideas", response_model=IdeaResponse)
def create_idea(
    idea_data: IdeaCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Save an idea to the vault."""
    project = db.query(Project).filter(
        Project.id == idea_data.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    new_idea = Idea(**idea_data.dict())
    db.add(new_idea)
    db.commit()
    db.refresh(new_idea)
    return IdeaResponse.from_orm(new_idea)


@router.get("/{project_id}/ideas", response_model=List[IdeaResponse])
def get_ideas(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all ideas in the vault for a project."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    ideas = db.query(Idea).filter(Idea.project_id == project_id).all()
    return [IdeaResponse.from_orm(i) for i in ideas]


@router.delete("/ideas/{idea_id}")
def delete_idea(
    idea_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an idea from the vault."""
    idea = db.query(Idea).filter(Idea.id == idea_id).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")

    project = db.query(Project).filter(
        Project.id == idea.project_id,
        Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(idea)
    db.commit()
    return {"message": "Idea deleted"}