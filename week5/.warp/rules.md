# Warp AI Project Rules — Week 5

- Keep all code changes strictly scoped to `week5/` (`backend/`, `frontend/`, `docs/`, `.warp/`).
- Use Pydantic v2 (`ConfigDict(from_attributes=True)`) and validate all non-empty string fields.
- Ensure transactional atomicity for bulk endpoints (rollback completely if any target ID is missing).
- Always run `PYTHONPATH=. pytest -v backend/tests`, `ruff check backend`, and `black --check backend` from `week5/` before completing a task.
- Always dispose SQLAlchemy test engines (`engine.dispose()`) in `conftest.py` before deleting temp SQLite files.
- Never commit `.env`, `.venv/`, or `week5/data/app.db`.
