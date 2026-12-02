"""Action items API router.

Refactored in Exercise 3 with Pydantic contracts and explicit error handling,
and extended in Exercise 4 with ``POST /action-items/extract-llm``.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from .. import db
from ..schemas import (
    ActionItemDoneRequest,
    ActionItemDoneResponse,
    ActionItemResponse,
    ExtractedActionItem,
    ExtractRequest,
    ExtractResponse,
)
from ..services.extract import extract_action_items, extract_action_items_llm

router = APIRouter(prefix="/action-items", tags=["action-items"])


def _persist_extracted_items(text: str, save_note: bool, items: list[str]) -> ExtractResponse:
    """Optionally save the source note, store extracted action items, and return response."""
    note_id: int | None = db.insert_note(text) if save_note else None
    ids = db.insert_action_items(items, note_id=note_id)
    return ExtractResponse(
        note_id=note_id,
        items=[ExtractedActionItem(id=i, text=t) for i, t in zip(ids, items, strict=True)],
    )


@router.post("/extract", response_model=ExtractResponse)
def extract(payload: ExtractRequest) -> ExtractResponse:
    items = extract_action_items(payload.text)
    return _persist_extracted_items(payload.text, payload.save_note, items)


# Exercise 4: LLM-powered action item extraction endpoint
@router.post("/extract-llm", response_model=ExtractResponse)
def extract_llm(payload: ExtractRequest) -> ExtractResponse:
    try:
        items = extract_action_items_llm(payload.text)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM extraction failed: {exc}",
        ) from exc
    return _persist_extracted_items(payload.text, payload.save_note, items)


@router.get("", response_model=list[ActionItemResponse])
def list_all(note_id: int | None = None) -> list[ActionItemResponse]:
    rows = db.list_action_items(note_id=note_id)
    return [
        ActionItemResponse(
            id=r["id"],
            note_id=r["note_id"],
            text=r["text"],
            done=bool(r["done"]),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("/{action_item_id}/done", response_model=ActionItemDoneResponse)
def mark_done(action_item_id: int, payload: ActionItemDoneRequest) -> ActionItemDoneResponse:
    updated = db.mark_action_item_done(action_item_id, payload.done)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="action item not found",
        )
    return ActionItemDoneResponse(id=action_item_id, done=payload.done)
