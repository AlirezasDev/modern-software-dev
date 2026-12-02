"""Unit tests for heuristic and LLM-powered action item extraction (Exercise 2)."""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest

from ..app.schemas import ActionItemList
from ..app.services import extract as extract_module
from ..app.services.extract import extract_action_items, extract_action_items_llm


def test_extract_bullets_and_checkboxes():
    text = """
    Notes from meeting:
    - [ ] Set up database
    * implement API extract endpoint
    1. Write tests
    Some narrative sentence.
    """.strip()

    items = extract_action_items(text)
    assert "Set up database" in items
    assert "implement API extract endpoint" in items
    assert "Write tests" in items


# ---------------------------------------------------------------------------
# Exercise 2: Unit tests for extract_action_items_llm()
# ---------------------------------------------------------------------------


def test_extract_llm_empty_and_whitespace_skips_api_call():
    """Empty or whitespace-only inputs should immediately return [] without calling an LLM."""
    with (
        patch.object(extract_module, "_call_gemini_structured") as mock_gemini,
        patch.object(extract_module, "_call_ollama_structured") as mock_ollama,
    ):
        assert extract_action_items_llm("") == []
        assert extract_action_items_llm("   \n\t  ") == []
        mock_gemini.assert_not_called()
        mock_ollama.assert_not_called()


def test_extract_llm_bullet_list_and_checkboxes(monkeypatch):
    """Bullet lists and checkboxes are extracted and normalized cleanly."""
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    text = """
    Sprint planning:
    - [ ] Set up SQLite schema
    * Implement /action-items/extract-llm endpoint
    1. Write pytest suite
    """.strip()

    expected = ActionItemList(
        items=[
            "Set up SQLite schema",
            "Implement /action-items/extract-llm endpoint",
            "Write pytest suite",
        ]
    )
    with patch.object(extract_module, "_call_gemini_structured", return_value=expected) as mock_fn:
        items = extract_action_items_llm(text)

    mock_fn.assert_called_once()
    assert items == [
        "Set up SQLite schema",
        "Implement /action-items/extract-llm endpoint",
        "Write pytest suite",
    ]


def test_extract_llm_keyword_prefixed_lines(monkeypatch):
    """Keyword-prefixed lines (TODO:, Action:, Next:) are extracted cleanly."""
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    text = """
    TODO: Refactor database connection context manager
    Action: Add GET /notes endpoint
    Next: Generate README documentation
    Just a status update with no action.
    """.strip()

    expected = ActionItemList(
        items=[
            "Refactor database connection context manager",
            "Add GET /notes endpoint",
            "Generate README documentation",
        ]
    )
    with patch.object(extract_module, "_call_gemini_structured", return_value=expected):
        items = extract_action_items_llm(text)

    assert len(items) == 3
    assert "Refactor database connection context manager" in items
    assert "Add GET /notes endpoint" in items
    assert "Generate README documentation" in items


def test_extract_llm_deduplicates_and_strips_items(monkeypatch):
    """Duplicate items (case-insensitive) and blank entries are removed while preserving order."""
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    raw_result = ActionItemList(
        items=[
            "  Write unit tests  ",
            "",
            "write unit tests",
            "Deploy to staging",
            "   ",
            "DEPLOY TO STAGING",
        ]
    )
    with patch.object(extract_module, "_call_gemini_structured", return_value=raw_result):
        items = extract_action_items_llm("Write unit tests and deploy to staging.")

    assert items == ["Write unit tests", "Deploy to staging"]


def test_extract_llm_uses_ollama_provider_when_configured(monkeypatch):
    """Setting LLM_PROVIDER=ollama dispatches to the Ollama structured-output helper."""
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.1:8b")
    expected = ActionItemList(items=["Review PR #42"])

    with patch.object(extract_module, "_call_ollama_structured", return_value=expected) as mock_fn:
        items = extract_action_items_llm("Please review PR #42 before Friday.")

    mock_fn.assert_called_once_with(
        text="Please review PR #42 before Friday.",
        model="llama3.1:8b",
    )
    assert items == ["Review PR #42"]


def test_extract_llm_propagates_provider_errors(monkeypatch):
    """Provider errors propagate clearly so the API router can map them to 5xx responses."""
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    with patch.object(
        extract_module,
        "_call_gemini_structured",
        side_effect=RuntimeError("API key missing"),
    ):
        with pytest.raises(RuntimeError, match="API key missing"):
            extract_action_items_llm("- [ ] Fix login bug")


@pytest.mark.skipif(
    not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")),
    reason="GEMINI_API_KEY not set; skipping live Gemini integration test",
)
def test_extract_llm_live_gemini_integration(monkeypatch):
    """Live integration test verifying Gemini structured output on realistic meeting notes."""
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    notes = """
    Weekly sync notes:
    We talked about Q3 priorities and team morale.
    - [ ] Finalize database migration script by Thursday
    TODO: Share the API documentation with frontend engineers
    Action: Add integration tests for the new /notes endpoint
    """.strip()

    items = extract_action_items_llm(notes)
    assert len(items) >= 3
    joined = " ".join(items).lower()
    assert "migration" in joined
    assert "documentation" in joined
    assert "integration tests" in joined or "/notes" in joined
