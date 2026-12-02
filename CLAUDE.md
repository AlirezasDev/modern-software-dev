# CLAUDE.md — CS146S: The Modern Software Developer

Repository-wide guidance for autonomous coding agents working in this workspace.

## Repository Layout
- `week1/` — Prompting techniques (K-shot, CoT, Tool Calling, Self-Consistency, RAG, Reflexion) with `llm_client.py` (Gemini + Ollama).
- `week2/` — Action Item Extractor (FastAPI + SQLite + Gemini structured outputs).
- `week3/` — Custom GitHub Explorer MCP Server (STDIO + Streamable HTTP with Bearer Auth).
- `week4/` — Developer Command Center starter (FastAPI + SQLAlchemy + static frontend + pytest + ruff/black).

## Environment & Tooling
- Python 3.12 virtual environment lives at `.venv/` (managed with `uv`).
- Always run tests and linters via `.venv/Scripts/pytest.exe`, `.venv/Scripts/ruff.exe`, and `.venv/Scripts/black.exe` (or `poetry run ...`).
- Never commit `.env`, `.venv/`, `*.db`, or API keys.

## Standard Engineering Workflow (TDD Gate)
1. Read the relevant module, router, schema, and tests before editing.
2. Write or update failing unit/integration tests first.
3. Implement minimal, well-typed code to make tests pass.
4. Run `pytest`, `ruff check`, and `black --check` before declaring a task complete.
5. Keep API documentation (`docs/API.md` / `README.md`) in sync with `/openapi.json`.

## Safety Guardrails
- **Allowed without confirmation**: `pytest`, `ruff check`, `black --check`, read-only `git status`/`git diff`/`git log`.
- **Avoid / require explicit approval**: destructive git commands (`git reset --hard`, `git push --force`), deleting SQLite databases outside tests, or modifying `.env`.
