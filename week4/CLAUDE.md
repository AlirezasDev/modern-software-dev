# week4/CLAUDE.md — Week 4 Developer Command Center Guide

Focused instructions for working inside `week4/`.

## Entry Points & Architecture
- **App entrypoint**: `week4/backend/app/main.py` (mounts `frontend/` at `/static`, serves `index.html` at `/`, includes `notes` and `action_items` routers).
- **Database & Seed**: `week4/backend/app/db.py` (SQLAlchemy + SQLite `data/app.db`) and `week4/data/seed.sql`.
- **Models & Schemas**: `week4/backend/app/models.py`, `week4/backend/app/schemas.py`.
- **Routers**: `week4/backend/app/routers/notes.py`, `week4/backend/app/routers/action_items.py`.
- **Services**: `week4/backend/app/services/extract.py`.
- **Frontend**: `week4/frontend/index.html`, `week4/frontend/app.js`, `week4/frontend/styles.css`.
- **Tests**: `week4/backend/tests/` (`conftest.py`, `test_notes.py`, `test_action_items.py`, `test_extract.py`).
- **Docs**: `week4/docs/TASKS.md`, `week4/docs/API.md`.

## Running & Verifying (from `week4/`)
- Run server: `uvicorn backend.app.main:app --reload`
- Run tests: `PYTHONPATH=. pytest -v backend/tests`
- Format & lint: `black backend` and `ruff check backend`

## Conventions
- All FastAPI endpoints must declare explicit `response_model` and status codes.
- Validate request bodies in `schemas.py` (reject empty/whitespace-only strings with HTTP 422).
- Always dispose SQLAlchemy test engines (`engine.dispose()`) before deleting temp SQLite files on Windows.
- After any route or schema change, run `/docs-sync` to keep `docs/API.md` aligned with `/openapi.json`.
