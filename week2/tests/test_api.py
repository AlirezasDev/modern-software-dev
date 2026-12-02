"""End-to-end API tests for the Week 2 FastAPI application (Exercises 3 & 4)."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from ..app import db
from ..app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Provide a FastAPI TestClient backed by an isolated temporary SQLite database."""
    test_db = tmp_path / "test_app.db"
    monkeypatch.setattr(db, "DB_PATH", test_db)
    with TestClient(app) as test_client:
        yield test_client


def test_index_serves_frontend_with_new_buttons(client: TestClient):
    res = client.get("/")
    assert res.status_code == 200
    assert 'id="extract"' in res.text
    assert 'id="extract-llm"' in res.text
    assert 'id="list-notes"' in res.text


def test_notes_crud_and_list(client: TestClient):
    # Initially empty
    res = client.get("/notes")
    assert res.status_code == 200
    assert res.json() == []

    # Create a note
    created = client.post("/notes", json={"content": "  First meeting note  "})
    assert created.status_code == 201
    note = created.json()
    assert note["content"] == "First meeting note"
    assert isinstance(note["id"], int)

    # Fetch single note
    fetched = client.get(f"/notes/{note['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == note["id"]

    # List notes includes newly created note
    listed = client.get("/notes")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["content"] == "First meeting note"

    # Missing note returns 404
    assert client.get("/notes/99999").status_code == 404

    # Blank note returns 422 validation error
    assert client.post("/notes", json={"content": "   "}).status_code == 422


def test_extract_heuristic_and_mark_done(client: TestClient):
    payload = {
        "text": "- [ ] Set up database\n- Write unit tests",
        "save_note": True,
    }
    res = client.post("/action-items/extract", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["note_id"] is not None
    assert len(body["items"]) == 2

    item_id = body["items"][0]["id"]
    done_res = client.post(f"/action-items/{item_id}/done", json={"done": True})
    assert done_res.status_code == 200
    assert done_res.json() == {"id": item_id, "done": True}

    # Filter action items by note_id
    listed = client.get("/action-items", params={"note_id": body["note_id"]})
    assert listed.status_code == 200
    items_by_id = {item["id"]: item for item in listed.json()}
    assert items_by_id[item_id]["done"] is True

    # Nonexistent action item returns 404
    assert client.post("/action-items/99999/done", json={"done": True}).status_code == 404


def test_extract_llm_endpoint_success_and_errors(client: TestClient):
    with patch(
        "week2.app.routers.action_items.extract_action_items_llm",
        return_value=["Ship v1 release", "Update changelog"],
    ):
        res = client.post(
            "/action-items/extract-llm",
            json={"text": "We should ship v1 release and update changelog.", "save_note": True},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["note_id"] is not None
    assert [it["text"] for it in body["items"]] == ["Ship v1 release", "Update changelog"]

    # Missing API key -> 503 Service Unavailable
    with patch(
        "week2.app.routers.action_items.extract_action_items_llm",
        side_effect=RuntimeError("GEMINI_API_KEY is not set"),
    ):
        err_503 = client.post("/action-items/extract-llm", json={"text": "Do task"})
    assert err_503.status_code == 503

    # Unexpected provider error -> 502 Bad Gateway
    with patch(
        "week2.app.routers.action_items.extract_action_items_llm",
        side_effect=ValueError("malformed payload"),
    ):
        err_502 = client.post("/action-items/extract-llm", json={"text": "Do task"})
    assert err_502.status_code == 502
