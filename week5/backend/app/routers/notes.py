from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import ActionItem, Note, Tag
from ..schemas import (
    ActionItemRead,
    NoteCreate,
    NoteExtractResponse,
    NoteRead,
    NoteTagAttach,
    NoteUpdate,
    PaginatedNotesRead,
    TagRead,
)
from ..services.extract import extract_note_metadata

router = APIRouter(prefix="/notes", tags=["notes"])


def _get_or_create_tag(db: Session, name: str) -> Tag:
    existing = db.execute(select(Tag).where(Tag.name == name)).scalar_one_or_none()
    if existing:
        return existing
    tag = Tag(name=name)
    db.add(tag)
    db.flush()
    db.refresh(tag)
    return tag


@router.get("/", response_model=list[NoteRead])
def list_notes(
    tag: str | None = None,
    db: Session = Depends(get_db),
) -> list[NoteRead]:
    stmt = select(Note).options(selectinload(Note.tags)).order_by(Note.id.desc())
    if tag and tag.strip():
        normalized = tag.strip().lstrip("#").lower()
        stmt = stmt.join(Note.tags).where(Tag.name == normalized)
    rows = db.execute(stmt).scalars().unique().all()
    return [NoteRead.model_validate(row) for row in rows]


@router.post("/", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)) -> NoteRead:
    note = Note(title=payload.title, content=payload.content)
    db.add(note)
    db.flush()
    db.refresh(note)
    return NoteRead.model_validate(note)


# Task 2: Case-insensitive search with pagination and sorting
@router.get("/search/", response_model=PaginatedNotesRead)
def search_notes(
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    sort: str = Query(default="created_desc", pattern="^(created_desc|title_asc)$"),
    db: Session = Depends(get_db),
) -> PaginatedNotesRead:
    base_stmt = select(Note)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        base_stmt = base_stmt.where((Note.title.ilike(pattern)) | (Note.content.ilike(pattern)))

    total = db.execute(select(func.count()).select_from(base_stmt.subquery())).scalar_one()

    order_col = Note.title.asc() if sort == "title_asc" else Note.id.desc()
    paged_stmt = (
        base_stmt.options(selectinload(Note.tags))
        .order_by(order_col)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = db.execute(paged_stmt).scalars().unique().all()
    return PaginatedNotesRead(
        items=[NoteRead.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, db: Session = Depends(get_db)) -> NoteRead:
    note = db.execute(
        select(Note).options(selectinload(Note.tags)).where(Note.id == note_id)
    ).scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return NoteRead.model_validate(note)


# Task 3: Full Notes CRUD (update & delete)
@router.put("/{note_id}", response_model=NoteRead)
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)) -> NoteRead:
    note = db.execute(
        select(Note).options(selectinload(Note.tags)).where(Note.id == note_id)
    ).scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    if payload.title is None and payload.content is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one of title or content must be provided",
        )
    if payload.title is not None:
        note.title = payload.title
    if payload.content is not None:
        note.content = payload.content
    db.add(note)
    db.flush()
    db.refresh(note)
    return NoteRead.model_validate(note)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> Response:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    db.delete(note)
    db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Task 5: Attach & detach tags on a note
@router.post("/{note_id}/tags", response_model=NoteRead)
def attach_tag_to_note(
    note_id: int,
    payload: NoteTagAttach,
    db: Session = Depends(get_db),
) -> NoteRead:
    note = db.execute(
        select(Note).options(selectinload(Note.tags)).where(Note.id == note_id)
    ).scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    if payload.tag_id is not None:
        tag = db.get(Tag, payload.tag_id)
        if not tag:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    elif payload.name is not None:
        tag = _get_or_create_tag(db, payload.name)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either tag_id or name",
        )

    if tag not in note.tags:
        note.tags.append(tag)
        db.flush()
        db.refresh(note)
    return NoteRead.model_validate(note)


@router.delete("/{note_id}/tags/{tag_id}", response_model=NoteRead)
def detach_tag_from_note(note_id: int, tag_id: int, db: Session = Depends(get_db)) -> NoteRead:
    note = db.execute(
        select(Note).options(selectinload(Note.tags)).where(Note.id == note_id)
    ).scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    target = next((t for t in note.tags if t.id == tag_id), None)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag is not attached to this note",
        )
    note.tags.remove(target)
    db.flush()
    db.refresh(note)
    return NoteRead.model_validate(note)


# Task 6: Extract #hashtags and action items with optional apply=true persistence
@router.post("/{note_id}/extract", response_model=NoteExtractResponse)
def extract_from_note(
    note_id: int,
    apply: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> NoteExtractResponse:
    note = db.execute(
        select(Note).options(selectinload(Note.tags)).where(Note.id == note_id)
    ).scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    meta = extract_note_metadata(note.content)
    created_items: list[ActionItem] = []
    attached_tags: list[Tag] = []

    if apply:
        for desc in meta["action_items"]:
            item = ActionItem(description=desc, completed=False)
            db.add(item)
            created_items.append(item)
        for tag_name in meta["tags"]:
            tag = _get_or_create_tag(db, tag_name)
            if tag not in note.tags:
                note.tags.append(tag)
            attached_tags.append(tag)
        db.flush()
        for item in created_items:
            db.refresh(item)
        for tag in attached_tags:
            db.refresh(tag)

    return NoteExtractResponse(
        note_id=note.id,
        applied=apply,
        extracted_items=meta["action_items"],
        extracted_tags=meta["tags"],
        created_items=[ActionItemRead.model_validate(i) for i in created_items],
        attached_tags=[TagRead.model_validate(t) for t in attached_tags],
    )
