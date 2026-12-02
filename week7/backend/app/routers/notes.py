from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ActionItem, Note, Project
from ..schemas import (
    ActionItemRead,
    ExtractedTaskRead,
    NoteCreate,
    NoteExtractResponse,
    NotePatch,
    NoteRead,
)
from ..services.extract import extract_structured_items

router = APIRouter(prefix="/notes", tags=["notes"])

ALLOWED_SORT_FIELDS = {
    "id": Note.id,
    "title": Note.title,
    "created_at": Note.created_at,
    "updated_at": Note.updated_at,
}


@router.get("/", response_model=list[NoteRead])
def list_notes(
    db: Session = Depends(get_db),
    q: str | None = None,
    project_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    sort: str = Query("-created_at", description="Sort by field, prefix with - for desc"),
) -> list[NoteRead]:
    stmt = select(Note)
    if project_id is not None:
        stmt = stmt.where(Note.project_id == project_id)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where((Note.title.ilike(pattern)) | (Note.content.ilike(pattern)))

    sort_field = sort.lstrip("-")
    order_fn = desc if sort.startswith("-") else asc
    column = ALLOWED_SORT_FIELDS.get(sort_field, Note.created_at)
    # Secondary tie-breaker on id guarantees deterministic pagination order
    stmt = stmt.order_by(order_fn(column), order_fn(Note.id))

    rows = db.execute(stmt.offset(skip).limit(limit)).scalars().all()
    return [NoteRead.model_validate(row) for row in rows]


@router.post("/", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)) -> NoteRead:
    if payload.project_id is not None and not db.get(Project, payload.project_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    note = Note(title=payload.title, content=payload.content, project_id=payload.project_id)
    db.add(note)
    db.flush()
    db.refresh(note)
    return NoteRead.model_validate(note)


@router.patch("/{note_id}", response_model=NoteRead)
def patch_note(note_id: int, payload: NotePatch, db: Session = Depends(get_db)) -> NoteRead:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    if payload.title is None and payload.content is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for patch",
        )
    if payload.title is not None:
        note.title = payload.title
    if payload.content is not None:
        note.content = payload.content
    db.add(note)
    db.flush()
    db.refresh(note)
    return NoteRead.model_validate(note)


@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, db: Session = Depends(get_db)) -> NoteRead:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return NoteRead.model_validate(note)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> Response:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    db.delete(note)
    db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{note_id}/extract", response_model=NoteExtractResponse)
def extract_note_tasks(
    note_id: int,
    apply: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> NoteExtractResponse:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    tasks = extract_structured_items(note.content)
    created: list[ActionItem] = []
    if apply:
        for task in tasks:
            item = ActionItem(description=task.text, completed=False)
            db.add(item)
            created.append(item)
        db.flush()
        for item in created:
            db.refresh(item)

    return NoteExtractResponse(
        note_id=note.id,
        applied=apply,
        tasks=[
            ExtractedTaskRead(
                text=t.text,
                priority=t.priority,
                owner=t.owner,
                due_date=t.due_date,
                tags=t.tags,
            )
            for t in tasks
        ],
        created_items=[ActionItemRead.model_validate(i) for i in created],
    )
