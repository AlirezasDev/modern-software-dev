from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ActionItem
from ..schemas import (
    ActionItemCreate,
    ActionItemRead,
    BulkCompleteRequest,
    BulkCompleteResponse,
)

router = APIRouter(prefix="/action-items", tags=["action_items"])


# Task 4: Support filtering by completion state (?completed=true|false)
@router.get("/", response_model=list[ActionItemRead])
def list_items(
    completed: bool | None = None,
    db: Session = Depends(get_db),
) -> list[ActionItemRead]:
    stmt = select(ActionItem).order_by(ActionItem.id.asc())
    if completed is not None:
        stmt = stmt.where(ActionItem.completed == completed)
    rows = db.execute(stmt).scalars().all()
    return [ActionItemRead.model_validate(row) for row in rows]


@router.post("/", response_model=ActionItemRead, status_code=status.HTTP_201_CREATED)
def create_item(payload: ActionItemCreate, db: Session = Depends(get_db)) -> ActionItemRead:
    item = ActionItem(description=payload.description, completed=False)
    db.add(item)
    db.flush()
    db.refresh(item)
    return ActionItemRead.model_validate(item)


# Task 4: Transactional bulk-complete (rolls back if any requested ID is missing)
@router.post("/bulk-complete", response_model=BulkCompleteResponse)
def bulk_complete_items(
    payload: BulkCompleteRequest,
    db: Session = Depends(get_db),
) -> BulkCompleteResponse:
    unique_ids = list(dict.fromkeys(payload.ids))
    items = db.execute(select(ActionItem).where(ActionItem.id.in_(unique_ids))).scalars().all()
    found_ids = {item.id for item in items}
    missing_ids = [item_id for item_id in unique_ids if item_id not in found_ids]
    if missing_ids:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Action item(s) not found: {missing_ids}",
        )

    for item in items:
        item.completed = True
        db.add(item)
    db.flush()
    for item in items:
        db.refresh(item)

    return BulkCompleteResponse(
        updated_count=len(items),
        items=[ActionItemRead.model_validate(item) for item in items],
    )


@router.put("/{item_id}/complete", response_model=ActionItemRead)
def complete_item(item_id: int, db: Session = Depends(get_db)) -> ActionItemRead:
    item = db.get(ActionItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
    item.completed = True
    db.add(item)
    db.flush()
    db.refresh(item)
    return ActionItemRead.model_validate(item)
