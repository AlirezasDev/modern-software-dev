# Multi-Agent Concurrent Workflow Playbook (Warp Tabs + Git Worktrees)

## Goal
Run independent tasks from `week5/docs/TASKS.md` concurrently across isolated Warp agent tabs without file clobbering, then merge and verify cleanly.

## Worktree Isolation Setup
```bash
git worktree add ../wt-week5-notes 2025
git worktree add ../wt-week5-actions 2025
git worktree add ../wt-week5-tags 2025
```

## Concurrent Agent Roles & File Ownership
| Tab / Agent | Assigned Tasks (`TASKS.md`) | Exclusive File Ownership |
|---|---|---|
| **Agent 1 (Notes & Search)** | Task 2 (Paginated/sorted search) + Task 3 (Notes CRUD + optimistic UI) | `routers/notes.py`, `tests/test_notes.py` |
| **Agent 2 (Action Items)** | Task 4 (Completion filter + transactional bulk complete) | `routers/action_items.py`, `tests/test_action_items.py` |
| **Agent 3 (Tags & Extraction)** | Task 5 (Many-to-many Tags) + Task 6 (`#hashtag` & `- [ ]` extraction) | `models.py` (`Tag`/`note_tags`), `routers/tags.py`, `services/extract.py`, `tests/test_extract.py`, `tests/test_tags.py` |
| **Integrator (Main Tab)** | Shared `schemas.py`, `main.py`, `frontend/`, `docs/API.md`, final gate | Merges branches, resolves `schemas.py`/`main.py`, runs `test-and-lint` + `docs-sync` |

## Merge & Verification Checklist
1. Each worker tab runs `test-and-lint` in its own worktree before committing.
2. Integrator merges in dependency order: `tags` → `notes` → `actions`, then wires `frontend/index.html` & `frontend/app.js`.
3. Run full `pytest -v backend/tests && ruff check backend && black --check backend` and `docs-sync`.
4. Clean up worktrees: `git worktree remove ../wt-week5-notes ../wt-week5-actions ../wt-week5-tags`.
