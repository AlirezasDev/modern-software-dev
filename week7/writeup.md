# Week 7 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## Instructions

Fill out all of the `TODO`s in this file.

## Submission Details

Name: **Alireza Sepehri** \
SUNet ID: **N/A (Independent / IUST)** \
Citations: **Graphite Diamond AI Code Review docs (`graphite.dev`), FastAPI & Pydantic v2 documentation, SQLAlchemy 2.0 ORM relationship & foreign-key docs**

This assignment took me about **2** hours to do.


## Task 1: Add more endpoints and validations
a. Links to relevant commits/issues
> - Commit: [`ae8bf24`](https://github.com/AlirezasDev/modern-software-dev-assignments/commit/ae8bf24) (`Week 7 Task 1: Add DELETE/GET endpoints, Pydantic v2 validation, and sort allowlists`)

b. PR Description
> - **Problem & Approach**: The starter app lacked `DELETE /notes/{note_id}`, `GET /action-items/{item_id}`, and `DELETE /action-items/{item_id}`, allowed blank whitespace payloads, accepted negative `skip` / zero `limit` pagination parameters, and used unvalidated `getattr()` on `sort` fields. Implemented the missing endpoints, upgraded `schemas.py` to Pydantic v2 (`ConfigDict(from_attributes=True)` + whitespace stripping validators), bounded `skip >= 0` and `1 <= limit <= 200`, replaced `getattr()` with explicit `ALLOWED_SORT_FIELDS` dicts + secondary `id` tie-breaking, and migrated `main.py` to FastAPI `lifespan`.
> - **Testing**: `PYTHONPATH=. pytest -v backend/tests` (3/3 passed) and `ruff check backend` (0 errors). Added assertions for 422 blank payloads, 400 empty PATCH bodies, and 204/404 DELETE flows.
> - **Tradeoffs**: Invalid `sort` values fall back safely to `created_at` rather than returning 400, preserving backward compatibility with existing clients.

c. Graphite Diamond generated code review
> - **Summary**: Clean CRUD expansion and strong input validation.
> - **Key Review Comments**:
>   1. *Deterministic Pagination*: Highlighted the secondary tie-breaker `order_fn(Note.id)` / `order_fn(ActionItem.id)` as a good safeguard when rows share identical `created_at` timestamps in fast test inserts.
>   2. *PATCH Semantics*: Noted that returning `400 Bad Request` when an empty `{}` PATCH body is sent prevents silent no-op writes, though some REST consumers treat empty PATCH as an idempotent `200`.
>   3. *Test Fixture Hygiene*: Flagged `engine.dispose()` + `app.dependency_overrides.clear()` in `conftest.py` as essential to prevent cross-test state leakage and Windows SQLite file locks.

## Task 2: Extend extraction logic
a. Links to relevant commits/issues
> - Commit: [`6457c5b`](https://github.com/AlirezasDev/modern-software-dev-assignments/commit/6457c5b) (`Week 7 Task 2: Extend extraction with checkboxes, priorities, owners, due dates, and /notes/{id}/extract`)

b. PR Description
> - **Problem & Approach**: Starter `extract.py` only matched `todo:`, `action:`, and `!` lines as plain strings. Extended `week7/backend/app/services/extract.py` with a frozen `ExtractedTask` dataclass and `extract_structured_items()` supporting `- [ ]` / `* [ ]` checkboxes, `NEXT:`/`FIXME:` prefixes, inline `P0`–`P3` priorities, `@owner` assignees, `due:YYYY-MM-DD` dates, and deduplicated lowercase `#tags`, while keeping `extract_action_items()` backward-compatible. Exposed `POST /notes/{note_id}/extract?apply=false|true` in `routers/notes.py`.
> - **Testing**: `PYTHONPATH=. pytest -v backend/tests` (5/5 passed) and `ruff check backend` (0 errors). Added `test_extract_structured_items_parses_metadata` and `test_note_extract_endpoint_preview_and_apply`.
> - **Tradeoffs**: Regex-based metadata extraction is deterministic and zero-latency, though ambiguous natural-language dates (e.g., "next Friday") would require an LLM parser in a follow-up.

c. Graphite Diamond generated code review
> - **Summary**: Well-structured regex parser with clean backward compatibility.
> - **Key Review Comments**:
>   1. *Date Validation*: Pointed out `DUE_RE` (`\d{4}-\d{2}-\d{2}`) validates format but not calendar validity (e.g. `2025-02-31` would match); recommended `datetime.date.fromisoformat()` if strict calendar validation is needed later.
>   2. *Idempotency on `apply=true`*: Noted that calling `POST /notes/{id}/extract?apply=true` twice creates duplicate `ActionItem` rows unless deduplicated against existing items.
>   3. *Import Ordering*: Caught stdlib import ordering (`dataclasses` vs `re`), resolved cleanly with `ruff`.

## Task 3: Try adding a new model and relationships
a. Links to relevant commits/issues
> - Commit: [`def7a83`](https://github.com/AlirezasDev/modern-software-dev-assignments/commit/def7a83) (`Week 7 Task 3: Add Project model, relationships to Note/ActionItem, and /projects router`)

b. PR Description
> - **Problem & Approach**: Added a `Project` ORM model (`id`, `name` unique+indexed, `description`, `TimestampMixin`) in `models.py` with one-to-many relationships to `Note` and `ActionItem` via nullable indexed `project_id` foreign keys (`ondelete="SET NULL"`). Upgraded `TimestampMixin` from deprecated `datetime.utcnow` to timezone-aware `datetime.now(UTC)`. Added `routers/projects.py` (`GET/POST /projects/`, `GET/DELETE /projects/{id}`, `GET /projects/{id}/notes`, `GET /projects/{id}/action-items`) and optional `project_id` creation & filtering on `/notes/` and `/action-items/`.
> - **Testing**: `PYTHONPATH=. pytest -v backend/tests` (6/6 passed, 0 warnings) and `ruff check backend` (0 errors). Verified duplicate project `409`, missing `project_id` `404`, relationship filtering, and non-destructive `DELETE /projects/{id}`.
> - **Tradeoffs**: Chose `ON DELETE SET NULL` (plus explicit SQLAlchemy nullification in `delete_project` for SQLite connections without `PRAGMA foreign_keys=ON`) so deleting a project preserves user notes and action items instead of cascade-deleting data.

c. Graphite Diamond generated code review
> - **Summary**: Solid relational modeling and zero deprecation warnings.
> - **Key Review Comments**:
>   1. *SQLite FK Enforcement*: Approved the explicit nullification loop in `delete_project` because SQLite disables `PRAGMA foreign_keys` by default unless configured on every connection event.
>   2. *PATCH `project_id` Validation*: Noted that `create_note` and `create_item` verify `db.get(Project, payload.project_id)`, and suggested adding the same check to `patch_note` / `patch_item` if clients re-parent existing notes to a different project.
>   3. *Schema Migration Note*: Reminded that existing `data/app.db` files created before Task 3 need to be recreated or migrated via Alembic to add the `project_id` column.

## Task 4: Improve tests for pagination and sorting
a. Links to relevant commits/issues
> - Commit: [`9919564`](https://github.com/AlirezasDev/modern-software-dev-assignments/commit/9919564) (`Week 7 Task 4: Add comprehensive pagination and sorting test suite`)

b. PR Description
> - **Problem & Approach**: Starter tests only checked `limit=10` on a single item. Added `week7/backend/tests/test_pagination_sorting.py` covering multi-page `skip`/`limit` slicing (full pages, partial final page, past-end empty page), ascending and descending sort fields (`title`, `-title`, `description`, `-description`), combined `completed` filtering + sorting + pagination, safe fallback on unknown sort columns, and `422` validation on out-of-range `skip` (`< 0`) and `limit` (`0`, `> 200`).
> - **Testing**: `PYTHONPATH=. pytest -v backend/tests` (8/8 passed in `0.82s`, 0 warnings), `ruff check backend` (0 errors), `black --check` clean.
> - **Tradeoffs**: Uses an isolated temp SQLite database per test; fast (<1s) and deterministic.

c. Graphite Diamond generated code review
> - **Summary**: High-signal boundary coverage across both collection endpoints.
> - **Key Review Comments**:
>   1. *Combined Filter Coverage*: Praised testing `completed=False` combined with `sort=-description` and `limit=1`, which catches ordering-before-filtering bugs.
>   2. *Formatting Nit*: Flagged line wrapping in `test_pagination_sorting.py` relative to Black's 100-char limit (formatted cleanly).

## Brief Reflection
a. The types of comments you typically made in your manual reviews (e.g., correctness, performance, security, naming, test gaps, API shape, UX, docs).
> My manual reviews focused primarily on **correctness & data safety** (e.g., choosing `ON DELETE SET NULL` instead of `CASCADE` on `Project` deletion, adding explicit SQLite nullification when `PRAGMA foreign_keys` is off), **security** (replacing dynamic `getattr()` sort lookups with explicit `ALLOWED_SORT_FIELDS` dicts), **API shape & status codes** (`201`/`204`/`400`/`404`/`409`/`422`), and **cross-platform reliability** (`engine.dispose()` for Windows temp SQLite teardown, timezone-aware `datetime.now(UTC)`).

b. A comparison of **your** comments vs. **Graphite’s** AI-generated comments for each PR.
> - **Task 1**: Both flagged deterministic tie-breaking on `ORDER BY` and fixture cleanup; AI additionally noted REST nuance around empty `{}` PATCH payloads.
> - **Task 2**: I focused on regex coverage and backward compatibility; AI caught the calendar-validity edge case (`2025-02-31`) and repeated `apply=true` duplicate-creation idempotency.
> - **Task 3**: I caught SQLite's disabled-by-default foreign keys and `datetime.utcnow` deprecation; AI caught the symmetry gap on `project_id` validation in `PATCH` vs `POST` and reminded about DB migration for existing SQLite files.
> - **Task 4**: I focused on boundary matrix completeness; AI caught Black formatting drift and confirmed filter+sort ordering composition.

c. When the AI reviews were better/worse than yours (cite specific examples)
> - **Where AI was better**: Spotting subtle **cross-endpoint consistency and idempotency edge cases** quickly—such as `POST /notes/{id}/extract?apply=true` creating duplicates on repeated clicks, and `DUE_RE` accepting syntactically valid but impossible dates like `2025-02-31`.
> - **Where AI was worse**: AI occasionally raised **low-priority style/REST-philosophy nits** (e.g., whether empty PATCH should be 400 vs 200) and cannot replace domain judgment on **product data-retention tradeoffs** (e.g., deciding whether deleting a `Project` should orphan vs cascade-delete user `Note`s).

d. Your comfort level trusting AI reviews going forward and any heuristics for when to rely on them.
> I am **highly comfortable using AI code review as a mandatory first-pass reviewer**, paired with human sign-off for architectural and security-critical changes. My heuristics:
> 1. **Rely heavily on AI** for edge-case spotting (nullability, regex boundaries, idempotency, missing validation symmetry, N+1 queries, and style/lint drift).
> 2. **Always review manually** for schema migrations, auth/CORS/SQL security boundaries, destructive delete semantics, and API contract changes.
> 3. **Pair AI review with deterministic gates** (`pytest`, `ruff`, `black`, SAST) so AI focuses on logic rather than formatting.
