# DevPulse v1 — FastAPI + SQLite + Vanilla JS

Python (non-JS) backend using **FastAPI** and **SQLite** with an XSS-safe Vanilla HTML/CSS/JS frontend.

## Prerequisites
- Python 3.12+ with `fastapi`, `uvicorn`, `pydantic`, `pytest`, `httpx` installed (root `.venv`).

## Environment Variables
- `DEVPULSE_V1_DB` (optional): SQLite file path (default: `week8/v1-fastapi-sqlite-vanilla/data/devpulse.db`).

## Run Locally
From the repository root:
```bash
uvicorn week8.v1-fastapi-sqlite-vanilla.app:app --reload --port 8001
```
Open http://127.0.0.1:8001/ (OpenAPI docs at http://127.0.0.1:8001/docs).

## Run Tests
```bash
pytest -v week8/v1-fastapi-sqlite-vanilla/test_app.py
```

## Notes & Manual Fixes
- Uses parameterized SQLite queries and `textContent` DOM nodes to avoid SQLi and XSS.
- Added `lifespan` DB initialization so tests can swap `DB_PATH` cleanly.
