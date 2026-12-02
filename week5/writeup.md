# Week 5 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## INSTRUCTIONS

Fill out all of the `TODO`s in this file.

## SUBMISSION DETAILS

Name: **Alireza Sepehri** \
SUNet ID: **N/A (Independent / IUST)** \
Citations: **Warp Agentic Development Environment docs (`warp.dev`), Warp University (`warp.dev/university`), Git Worktrees docs, FastAPI & SQLAlchemy 2.0 documentation**

This assignment took me about **2** hours to do.


## YOUR RESPONSES
### Automation A: Warp Drive saved prompts, rules, MCP servers

a. Design of each automation, including goals, inputs/outputs, steps
> Created a shareable Warp Drive configuration pack checked into `week5/.warp/`:
> 1. **Project Rules** (`week5/.warp/rules.md`): Enforces strict scoping to `week5/`, Pydantic v2 `ConfigDict` validation, transactional atomicity for bulk endpoints, Windows-safe `engine.dispose()` in test fixtures, and the mandatory `pytest` + `ruff` + `black` gate.
> 2. **Saved Workflow — `test-and-lint`** (`week5/.warp/workflows/test-and-lint.yaml`):
>    - *Input*: Optional `{{pytest_args}}` parameter (path or `-k` filter).
>    - *Steps*: Runs `PYTHONPATH=. pytest -v backend/tests {{pytest_args}} && ruff check backend && black --check backend` inside `week5/`.
>    - *Output*: Deterministic pass/fail verification across tests, lint, and formatting.
> 3. **Saved Workflow — `docs-sync`** (`week5/.warp/workflows/docs-sync.yaml`):
>    - *Input*: None.
>    - *Steps*: Uses `TestClient(app).get('/openapi.json')` headlessly (no live server needed) to dump all active routes and compare against `week5/docs/API.md`.
>    - *Output*: Exact route inventory used to keep `week5/docs/API.md` synchronized with zero drift.
> 4. **MCP Integration** (`week5/.warp/mcp-config.json`): Connects Warp to our custom Week 3 `github-explorer` MCP server over STDIO for repo/issue lookups without leaving the terminal.

b. Before vs. after (i.e. manual workflow vs. automated workflow)
> - **Before**: Switching between test runs, ruff, black, and manual OpenAPI inspection required chaining multiple shell commands with `PYTHONPATH` overrides and manually tracking which endpoints changed across `notes.py`, `action_items.py`, and `tags.py`.
> - **After**: Running `test-and-lint` and `docs-sync` from Warp Drive executes the entire verification + schema audit pipeline in one parameterized, repeatable step.

c. Autonomy levels used for each completed task (what code permissions, why, and how you supervised)
> - **Read & verification commands (`pytest`, `ruff`, `black --check`, `/openapi.json` dump)**: Full auto-approve (read-only, zero side effects).
> - **File edits inside `week5/`**: Supervised per-task review via `git diff` after each feature landed.
> - **Git mutations & destructive commands**: Manual approval only (never auto-approved `git reset` or DB deletion).

d. (if applicable) Multi‑agent notes: roles, coordination strategy, and concurrency wins/risks/failures
> Warp Drive rules (`week5/.warp/rules.md`) served as the shared contract read by every concurrent agent tab in Automation B, ensuring consistent Pydantic v2 schemas, status codes (`201`, `204`, `400`, `404`, `409`, `422`), and formatting across parallel workstreams.

e. How you used the automation (what pain point it resolves or accelerates)
> Eliminated repeated `PYTHONPATH` setup errors, caught formatting/lint drift immediately across 16 Python files, and auto-verified all 12 OpenAPI paths / 17 operations when generating `week5/docs/API.md`.



### Automation B: Multi‑agent workflows in Warp

a. Design of each automation, including goals, inputs/outputs, steps
> Designed and executed a **3-worker + 1-integrator** concurrent workflow documented in `week5/.warp/multi-agent-playbook.md`, targeting **5 tasks** from `week5/docs/TASKS.md`:
> - **Agent 1 — Notes & Search** (*Task 2 [Medium]*: paginated/sorted `GET /notes/search/` + *Task 3 [Medium]*: `PUT`/`DELETE /notes/{id}` + optimistic UI): owns `routers/notes.py`, `tests/test_notes.py`.
> - **Agent 2 — Action Items** (*Task 4 [Medium]*: `?completed=true|false` filter + transactional `POST /action-items/bulk-complete`): owns `routers/action_items.py`, `tests/test_action_items.py`.
> - **Agent 3 — Tags & Extraction** (*Task 5 [Complex]*: `Tag` + `note_tags` many-to-many relation + `/tags` & `/notes/{id}/tags` + *Task 6 [Medium]*: `#hashtag` & `- [ ]` extraction + `POST /notes/{id}/extract?apply=true|false`): owns `models.py`, `routers/tags.py`, `services/extract.py`, `tests/test_extract.py`, `tests/test_tags.py`.
> - **Integrator (Main Tab)**: Coordinates shared `schemas.py`, `main.py`, and `frontend/` (`index.html`, `app.js`), merges in dependency order (`tags` → `notes` → `actions`), and runs `test-and-lint` + `docs-sync`.

b. Before vs. after (i.e. manual workflow vs. automated workflow)
> - **Before**: Implementing 5 interdependent backend/frontend features sequentially meant waiting on each feature's tests and refactors before starting the next, and juggling unrelated router changes in a single long context window.
> - **After**: Partitioning exclusive file ownership across concurrent agent tabs (isolated via `git worktree`) allowed Notes, Action Items, and Tags/Extraction to progress in parallel with clean, conflict-free integration.

c. Autonomy levels used for each completed task (what code permissions, why, and how you supervised)
> - **Task 2 (Medium) & Task 3 (Medium)**: High autonomy within `routers/notes.py` and `test_notes.py`; supervised integration into `frontend/app.js` to verify optimistic rollback logic.
> - **Task 4 (Medium)**: High autonomy within `routers/action_items.py` and `test_action_items.py`; explicitly audited the `db.rollback()` path when any ID in `bulk-complete` is missing.
> - **Task 5 (Complex) & Task 6 (Medium)**: Medium autonomy with schema review first on `models.py` (`note_tags` join table & indexes) before wiring `routers/tags.py` and `POST /notes/{id}/extract?apply=true`.

d. (if applicable) Multi‑agent notes: roles, coordination strategy, and concurrency wins/risks/failures
> - **Wins**: 3 independent routers and 4 test modules developed concurrently; full suite reached 8 comprehensive passing tests in `0.43s`.
> - **Risks & Mitigations**: Shared files (`schemas.py`, `main.py`, `frontend/app.js`) are the primary merge-conflict hotspot in concurrent agent sessions. Assigning those exclusively to the Integrator tab (while workers own disjoint router/service/test files) eliminated merge conflicts completely.

e. How you used the automation (what pain point it resolves or accelerates)
> Accelerated delivery of 5 medium-to-complex features (paginated/sorted search, full CRUD with optimistic rollback, filtered & transactional bulk action items, many-to-many tags with chip filtering, and preview/apply note extraction) while keeping every file `ruff`-clean, `black`-formatted, and 100% test-verified.


### (Optional) Automation C: Any Additional Automations
a. Design of each automation, including goals, inputs/outputs, steps
> **Indexing & Lifecycle Hardening** (Task 9 [Easy–Medium] + Windows-safe test isolation): Added SQLite indexes on `notes.title`, `tags.name`, `action_items.completed`, and composite PK on `note_tags`; migrated `week5/backend/app/main.py` to FastAPI `lifespan` with path resolution independent of current working directory; added `engine.dispose()` in `conftest.py` for clean temp DB teardown on Windows.

b. Before vs. after (i.e. manual workflow vs. automated workflow)
> - **Before**: Full-table scans on `notes.title` and `action_items.completed`, deprecated `@app.on_event("startup")`, and Windows `PermissionError` when unlinking temporary SQLite test databases.
> - **After**: Indexed lookups, clean ASGI lifespan startup, and deterministic cross-platform pytest runs.

c. Autonomy levels used for each completed task (what code permissions, why, and how you supervised)
> Supervised edits to `models.py`, `main.py`, and `conftest.py`, verified immediately with `pytest`, `ruff`, and `black --check`.

d. (if applicable) Multi‑agent notes: roles, coordination strategy, and concurrency wins/risks/failures
> Executed by the Integrator tab right before running the final verification gate so all 3 worker branches benefited from clean test teardown.

e. How you used the automation (what pain point it resolves or accelerates)
> Prevented flaky Windows test cleanup failures and ensured `week5/` starts and tests cleanly from any directory.
