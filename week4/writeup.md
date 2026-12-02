# Week 4 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## INSTRUCTIONS

Fill out all of the `TODO`s in this file.

## SUBMISSION DETAILS

Name: **Alireza Sepehri** \
SUNet ID: **N/A (Independent / IUST)** \
Citations: **Anthropic Claude Code Best Practices (`anthropic.com/engineering/claude-code-best-practices`), Claude Code SubAgents documentation (`docs.anthropic.com/en/docs/claude-code/sub-agents`), FastAPI & SQLAlchemy 2.0 documentation**

This assignment took me about **1.5** hours to do.


## YOUR RESPONSES
### Automation #1 — Repository & Week 4 `CLAUDE.md` Guidance Files
a. Design inspiration (e.g. cite the best-practices and/or sub-agents docs)
> Inspired directly by Anthropic's *Claude Code Best Practices* guide, specifically the sections on using hierarchical `CLAUDE.md` files (repo root + subproject folder) to document entry points, test/lint commands, TDD workflows, and explicit safety guardrails so every new agent session starts with accurate project context rather than rediscovering conventions.

b. Design of each automation, including goals, inputs/outputs, steps
> - **Files**: `CLAUDE.md` (repo root) and `week4/CLAUDE.md` (subproject-specific).
> - **Goal**: Give any coding agent immediate, deterministic knowledge of the repository structure, `.venv` tooling paths, FastAPI/SQLAlchemy entrypoints, Windows SQLite fixture disposal rules, and mandatory TDD + lint/format gates.
> - **Inputs**: Automatically loaded by the agent at session startup (no manual arguments).
> - **Outputs**: Consistent, guardrail-compliant edits, tests, and OpenAPI doc updates across every turn.
> - **Steps encoded**: Read target module & tests → write failing test → implement minimal typed code → run `pytest`, `ruff check`, and `black --check` → sync `docs/API.md`.

c. How to run it (exact commands), expected outputs, and rollback/safety notes
> - **How to run**: Loaded automatically when starting a Claude Code / coding agent session in the repository root or `week4/`. To verify the encoded quality gate manually from `week4/`:
>   ```bash
>   PYTHONPATH=. pytest -v backend/tests && ruff check backend && black --check backend
>   ```
> - **Expected output**: All tests pass, `ruff` reports `All checks passed!`, and `black --check` reports all files unchanged.
> - **Rollback / safety notes**: Explicitly forbids destructive git commands (`git reset --hard`, `git push --force`), committing `.env`/`*.db`, or mutating production SQLite files during tests. Changes can be reverted cleanly with `git checkout -- CLAUDE.md week4/CLAUDE.md`.

d. Before vs. after (i.e. manual workflow vs. automated workflow)
> - **Before**: Each new agent session had to explore files repeatedly, risked using deprecated Pydantic v1 `class Config` or `@app.on_event("startup")`, forgot `engine.dispose()` on Windows temp SQLite files, and had to be reminded to run `ruff` and `black`.
> - **After**: The agent immediately follows the exact directory map, Pydantic v2 + FastAPI `lifespan` conventions, and full test/lint/format verification gate on every task.

e. How you used the automation to enhance the starter application
> Guided the refactor of `week4/backend/app/main.py` (migrated from `@app.on_event("startup")` to FastAPI `lifespan` and resolved `frontend/`/`data/` paths relative to `week4/`), upgraded `week4/backend/app/schemas.py` to Pydantic v2 `ConfigDict` with whitespace validation, and fixed Windows temp DB cleanup (`engine.dispose()`) in `week4/backend/tests/conftest.py`.


### Automation #2 — Custom Slash Commands (`.claude/commands/*.md`)
a. Design inspiration (e.g. cite the best-practices and/or sub-agents docs)
> Inspired by the *Custom Slash Commands* section of *Claude Code Best Practices* and the assignment's recommended command patterns (`tests.md`, `docs-sync.md`, and TDD endpoint scaffolding), using `$ARGUMENTS` for parameterized repeatability and idempotent verification steps.

b. Design of each automation, including goals, inputs/outputs, steps
> Created three reusable slash commands checked into `.claude/commands/`:
> 1. **`/test-and-lint`** (`.claude/commands/test-and-lint.md`):
>    - *Input*: Optional `$ARGUMENTS` (pytest file path or `-k` filter).
>    - *Steps*: Runs `pytest -v backend/tests $ARGUMENTS`, `ruff check backend`, and `black --check backend`.
>    - *Output*: Structured pass/fail summary with exact file/line diagnostics.
> 2. **`/docs-sync`** (`.claude/commands/docs-sync.md`):
>    - *Input*: None (introspects live FastAPI app via `TestClient(app).get('/openapi.json')`).
>    - *Steps*: Dumps live OpenAPI JSON without needing a running server, compares every route/schema against `week4/docs/API.md`, updates `API.md`, and reports route deltas.
>    - *Output*: Zero-drift `week4/docs/API.md` + route delta summary.
> 3. **`/add-endpoint`** (`.claude/commands/add-endpoint.md`):
>    - *Input*: `$ARGUMENTS` endpoint specification (e.g. `PUT /notes/{id}`).
>    - *Steps*: Schema contract → failing test (red) → router/service implementation (green) → frontend wiring → `/test-and-lint` + `/docs-sync`.

c. How to run it (exact commands), expected outputs, and rollback/safety notes
> - **In Claude Code**: Invoke `/test-and-lint`, `/docs-sync`, or `/add-endpoint PUT /notes/{id}` directly in chat.
> - **Direct CLI equivalent for `/docs-sync` (from `week4/`)**:
>   ```bash
>   PYTHONPATH=. python -c "import json; from fastapi.testclient import TestClient; from backend.app.main import app; print(json.dumps(TestClient(app).get('/openapi.json').json(), indent=2))"
>   ```
> - **Expected output**: JSON OpenAPI spec listing all 7 paths / 11 operations, followed by synchronized `week4/docs/API.md`.
> - **Rollback / safety notes**: `/test-and-lint` is strictly read-only (`black --check` never mutates files). `/docs-sync` only touches `week4/docs/API.md` and is trivially revertible via `git checkout -- week4/docs/API.md`.

d. Before vs. after (i.e. manual workflow vs. automated workflow)
> - **Before**: Running pytest, ruff, and black required multiple manual commands, and `docs/API.md` had to be manually audited against routers after every endpoint addition—leading to frequent documentation drift.
> - **After**: One command verifies tests, lint, and formatting together; `/docs-sync` deterministically introspects `/openapi.json` to keep `week4/docs/API.md` 100% accurate.

e. How you used the automation to enhance the starter application
> Used `/add-endpoint` and `/test-and-lint` to implement and verify case-insensitive note search (`GET /notes/search/` via SQLAlchemy `.ilike()`), full Notes CRUD (`PUT /notes/{note_id}`, `DELETE /notes/{note_id}`), tag + action-item extraction (`extract_tags`, `extract_note_metadata`, and `POST /notes/{note_id}/extract`), and frontend controls in `week4/frontend/index.html` and `week4/frontend/app.js`. Then ran `/docs-sync` to generate `week4/docs/API.md` directly from `/openapi.json` with all 9 tests passing and 0 lint/format issues.


### *(Optional) Automation #3* — Role-Specialized SubAgents (`.claude/agents/*.md`)
*If you choose to build additional automations, feel free to detail them here!*

a. Design inspiration (e.g. cite the best-practices and/or sub-agents docs)
> Inspired by Anthropic's *SubAgents* documentation (`docs.anthropic.com/en/docs/claude-code/sub-agents`), which recommends separating concerns into specialized personas with isolated context windows and explicit handoff contracts to prevent test-cheating and documentation drift.

b. Design of each automation, including goals, inputs/outputs, steps
> Defined three cooperating subagents under `.claude/agents/`:
> 1. **`test-agent`** (`.claude/agents/test-agent.md`): Reads `week4/docs/TASKS.md`, writes isolated `pytest` tests (happy paths, 400/404/422 errors), verifies red/green status, and never modifies production code.
> 2. **`code-agent`** (`.claude/agents/code-agent.md`): Takes failing tests from `test-agent`, implements minimal typed backend (`schemas.py`, `routers/`, `services/`) and frontend (`index.html`, `app.js`) changes, and verifies `pytest` + `ruff` + `black`.
> 3. **`docs-agent`** (`.claude/agents/docs-agent.md`): Takes completed routes from `code-agent`, introspects `/openapi.json`, updates `week4/docs/API.md`, and checks `week4/docs/TASKS.md` alignment without altering business logic.

c. How to run it (exact commands), expected outputs, and rollback/safety notes
> - **How to run**: In Claude Code, delegate sequentially (`@test-agent` → `@code-agent` → `@docs-agent`) for any task in `week4/docs/TASKS.md` (or run `test-agent` and `docs-agent` in parallel on independent modules).
> - **Expected output**: `test-agent` delivers failing tests first, `code-agent` turns all 9 tests green with clean `ruff`/`black`, and `docs-agent` produces an up-to-date `week4/docs/API.md`.
> - **Rollback / safety notes**: Strict role boundaries ensure `test-agent` cannot weaken production code and `docs-agent` cannot alter backend logic. Each stage can be committed or reverted independently with `git diff` / `git checkout`.

d. Before vs. after (i.e. manual workflow vs. automated workflow)
> - **Before**: A single long conversation mixing test writing, backend implementation, frontend wiring, and doc updates often degraded in focus and skipped edge-case tests (like blank-string 422 validation or 404 checks).
> - **After**: Clear separation of responsibilities ensures every feature gets thorough negative test coverage (400/404/422), minimal clean implementation, and verified OpenAPI documentation.

e. How you used the automation to enhance the starter application
> Applied the `test-agent` → `code-agent` → `docs-agent` pipeline across all tasks in `week4/docs/TASKS.md`: expanded test coverage from 3 starter tests to 9 passing tests across `test_notes.py`, `test_action_items.py`, and `test_extract.py`; implemented `#tag` extraction, `POST /notes/{note_id}/extract`, `PUT`/`DELETE /notes/{note_id}`, case-insensitive search, and full frontend Search/Edit/Extract/Delete UI; and generated `week4/docs/API.md` synced to the live OpenAPI spec.
