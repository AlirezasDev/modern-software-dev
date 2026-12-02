# Week 2 — Action Item Extractor (Fall 2025)

A FastAPI + SQLite web application that converts free-form meeting notes into persistent, checkable action items using either deterministic heuristics or structured LLM extraction (Google Gemini API by default, with local Ollama support).

---

## Project Overview

The application provides:
- **Heuristic extraction** (`POST /action-items/extract`): parses bullet lists, checkboxes, keyword-prefixed lines (`TODO:`, `Action:`, `Next:`), and imperative sentences.
- **LLM-powered extraction** (`POST /action-items/extract-llm`): uses Pydantic structured outputs (`ActionItemList`) via Google Gemini (`gemini-3.5-flash-lite`) or local Ollama (`llama3.1:8b`) to extract clean, deduplicated tasks from arbitrary prose and checklists.
- **SQLite persistence**: stores notes and extracted action items with foreign-key enforcement (`PRAGMA foreign_keys = ON`) and safe connection context management.
- **Minimal web frontend** (`GET /`): raw HTML/JS interface supporting heuristic extraction, LLM extraction (`Extract LLM`), completion checkboxes, and viewing all saved notes (`List Notes`).

### Project Structure

```text
week2/
├── app/
│   ├── config.py              # Environment-backed Settings dataclass
│   ├── db.py                  # SQLite connection context manager & CRUD helpers
│   ├── main.py                # FastAPI app with lifespan DB initialization
│   ├── schemas.py             # Pydantic request/response & LLM output schemas
│   ├── routers/
│   │   ├── action_items.py    # /action-items endpoints (heuristic, LLM, list, done)
│   │   └── notes.py           # /notes endpoints (list, create, get)
│   └── services/
│       └── extract.py         # extract_action_items() & extract_action_items_llm()
├── frontend/
│   └── index.html             # Single-page HTML/JS client
├── tests/
│   ├── test_extract.py        # Unit & live integration tests for extraction
│   └── test_api.py            # FastAPI TestClient end-to-end API tests
├── assignment.md              # Assignment specification
├── writeup.md                 # Completed assignment write-up
└── README.md                  # This file
```

---

## Setup & Running Locally

### 1. Install Dependencies

Using `uv` (recommended) from the repository root:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe fastapi "uvicorn[standard]" sqlalchemy pydantic python-dotenv google-genai ollama pytest httpx ruff
```

Or with Poetry:

```bash
poetry install --no-interaction
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` in the repository root and set your Gemini API key:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=gemini-3.5-flash-lite
```

To use a local Ollama server instead:

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1:8b
```

Optional: override the SQLite database location with `WEEK2_DB_PATH`.

### 3. Start the Server

From the repository root:

```bash
uvicorn week2.app.main:app --reload
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser (interactive OpenAPI docs are available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)).

---

## API Endpoints

### Frontend
| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Serves the HTML frontend (`week2/frontend/index.html`). |
| `GET` | `/static/*` | Serves static assets from `week2/frontend/`. |

### Notes (`/notes`)
| Method | Path | Request Body | Response | Status Codes |
|---|---|---|---|---|
| `GET` | `/notes` | — | `list[NoteResponse]` (newest first) | `200` |
| `POST` | `/notes` | `{"content": "string"}` | `NoteResponse` (`id`, `content`, `created_at`) | `201`, `422` |
| `GET` | `/notes/{note_id}` | — | `NoteResponse` | `200`, `404` |

### Action Items (`/action-items`)
| Method | Path | Request Body / Query | Response | Status Codes |
|---|---|---|---|---|
| `POST` | `/action-items/extract` | `{"text": "string", "save_note": false}` | `ExtractResponse` (`note_id`, `items`) | `200`, `422` |
| `POST` | `/action-items/extract-llm` | `{"text": "string", "save_note": false}` | `ExtractResponse` (`note_id`, `items`) | `200`, `422`, `502`, `503` |
| `GET` | `/action-items` | Optional query `?note_id=<int>` | `list[ActionItemResponse]` | `200` |
| `POST` | `/action-items/{action_item_id}/done` | `{"done": true}` | `ActionItemDoneResponse` (`id`, `done`) | `200`, `404`, `422` |

---

## Running the Test Suite & Linter

Run all unit and API tests from the repository root:

```bash
pytest -v week2/tests
```

- Mocked unit tests and FastAPI `TestClient` tests run offline against an isolated temporary SQLite database.
- `test_extract_llm_live_gemini_integration` runs automatically when `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) is configured, and skips cleanly otherwise.

Run the Ruff linter:

```bash
ruff check week2
```
