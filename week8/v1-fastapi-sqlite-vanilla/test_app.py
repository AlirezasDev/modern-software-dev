import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

_SPEC = importlib.util.spec_from_file_location(
    "devpulse_v1_app", Path(__file__).resolve().parent / "app.py"
)
assert _SPEC and _SPEC.loader
v1_module = importlib.util.module_from_spec(_SPEC)
sys.modules["devpulse_v1_app"] = v1_module
_SPEC.loader.exec_module(v1_module)


def test_v1_full_crud_and_filters(tmp_path, monkeypatch):
    monkeypatch.setattr(v1_module, "DB_PATH", tmp_path / "test_v1.db")
    with TestClient(v1_module.app) as client:
        assert client.get("/").status_code == 200
        assert client.get("/api/stats").json() == {"total": 0, "open": 0, "done": 0}

        # Create tasks
        t1 = client.post(
            "/api/tasks",
            json={"title": "Build FastAPI backend", "notes": "Use SQLite", "priority": "high"},
        )
        assert t1.status_code == 201
        tid = t1.json()["id"]

        client.post("/api/tasks", json={"title": "Write docs", "priority": "low"})

        # Validation rejects blank title
        assert client.post("/api/tasks", json={"title": "   "}).status_code == 422

        # Search & filter
        assert len(client.get("/api/tasks", params={"q": "SQLite"}).json()) == 1
        assert len(client.get("/api/tasks", params={"priority": "high"}).json()) == 1

        # Update status -> done
        upd = client.put(f"/api/tasks/{tid}", json={"status": "done"})
        assert upd.status_code == 200
        assert upd.json()["status"] == "done"
        assert client.get("/api/stats").json() == {"total": 2, "open": 1, "done": 1}

        # Delete
        assert client.delete(f"/api/tasks/{tid}").status_code == 204
        assert client.delete(f"/api/tasks/{tid}").status_code == 404
