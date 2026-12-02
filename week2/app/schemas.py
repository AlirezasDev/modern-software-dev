"""Pydantic request and response contracts for the Week 2 Action Item Extractor.

Added as part of Exercise 3 (well-defined API contracts and validation schemas).
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class NoteCreate(BaseModel):
    """Request payload for creating a new note."""

    content: str = Field(..., min_length=1, description="Non-empty note content.")

    @field_validator("content")
    @classmethod
    def strip_and_validate_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("content must not be empty or whitespace")
        return cleaned


class NoteResponse(BaseModel):
    """Serialized note returned by the API."""

    id: int
    content: str
    created_at: str


class ExtractRequest(BaseModel):
    """Request payload for heuristic or LLM-powered action item extraction."""

    text: str = Field(..., min_length=1, description="Free-form notes text to extract from.")
    save_note: bool = Field(
        default=False,
        description="Whether to persist the input text as a note in SQLite.",
    )

    @field_validator("text")
    @classmethod
    def strip_and_validate_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("text must not be empty or whitespace")
        return cleaned


class ExtractedActionItem(BaseModel):
    """Compact action item returned immediately after extraction."""

    id: int
    text: str


class ExtractResponse(BaseModel):
    """Response payload for extraction endpoints."""

    note_id: int | None
    items: list[ExtractedActionItem]


class ActionItemResponse(BaseModel):
    """Full serialized action item returned by list endpoints."""

    id: int
    note_id: int | None
    text: str
    done: bool
    created_at: str


class ActionItemDoneRequest(BaseModel):
    """Request payload for updating an action item's completion state."""

    done: bool = True


class ActionItemDoneResponse(BaseModel):
    """Response payload confirming an action item's completion state."""

    id: int
    done: bool


class ActionItemList(BaseModel):
    """Structured output schema used by LLM-powered extraction (Exercise 1)."""

    items: list[str] = Field(
        default_factory=list,
        description="Concrete, actionable tasks extracted from the input notes.",
    )
