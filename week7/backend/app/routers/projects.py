from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ActionItem, Note, Project
from ..schemas import ActionItemRead, NoteRead, ProjectCreate, ProjectRead

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/", response_model=list[ProjectRead])
def list_projects(db: Session = Depends(get_db)) -> list[ProjectRead]:
    rows = db.execute(select(Project).order_by(Project.name.asc())).scalars().all()
    return [ProjectRead.model_validate(row) for row in rows]


@router.post("/", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> ProjectRead:
    existing = db.execute(select(Project).where(Project.name == payload.name)).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Project '{payload.name}' already exists",
        )
    project = Project(name=payload.name, description=payload.description)
    db.add(project)
    db.flush()
    db.refresh(project)
    return ProjectRead.model_validate(project)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, db: Session = Depends(get_db)) -> ProjectRead:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return ProjectRead.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)) -> Response:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    # Clear references explicitly for SQLite setups where PRAGMA foreign_keys may be off
    for note in db.execute(select(Note).where(Note.project_id == project_id)).scalars().all():
        note.project_id = None
    for item in (
        db.execute(select(ActionItem).where(ActionItem.project_id == project_id)).scalars().all()
    ):
        item.project_id = None
    db.delete(project)
    db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/notes", response_model=list[NoteRead])
def list_project_notes(project_id: int, db: Session = Depends(get_db)) -> list[NoteRead]:
    if not db.get(Project, project_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    rows = (
        db.execute(select(Note).where(Note.project_id == project_id).order_by(Note.id.asc()))
        .scalars()
        .all()
    )
    return [NoteRead.model_validate(row) for row in rows]


@router.get("/{project_id}/action-items", response_model=list[ActionItemRead])
def list_project_action_items(
    project_id: int,
    db: Session = Depends(get_db),
) -> list[ActionItemRead]:
    if not db.get(Project, project_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    rows = (
        db.execute(
            select(ActionItem)
            .where(ActionItem.project_id == project_id)
            .order_by(ActionItem.id.asc())
        )
        .scalars()
        .all()
    )
    return [ActionItemRead.model_validate(row) for row in rows]
