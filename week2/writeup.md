# Week 2 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## INSTRUCTIONS

Fill out all of the `TODO`s in this file.

## SUBMISSION DETAILS

Name: **Alireza Sepehri** \
SUNet ID: **N/A (Independent / IUST)** \
Citations: **FastAPI documentation (lifespan & Pydantic v2), Google GenAI Python SDK (`google-genai`) structured outputs, Ollama structured outputs docs**

This assignment took me about **1.5** hours to do.


## YOUR RESPONSES
For each exercise, please include what prompts you used to generate the answer, in addition to the location of the generated response. Make sure to clearly add comments in your code documenting which parts are generated.

### Exercise 1: Scaffold a New Feature
Prompt:
```
Analyze extract_action_items() in week2/app/services/extract.py and implement an LLM-powered alternative extract_action_items_llm(text: str) -> list[str]. Use structured JSON outputs backed by a Pydantic ActionItemList schema so the model reliably returns a JSON list of strings. Default to Google Gemini (google-genai with gemini-3.5-flash-lite) while supporting local Ollama when LLM_PROVIDER=ollama. Handle empty/whitespace-only inputs without making an API call, and strip/deduplicate results case-insensitively while preserving order.
```

Generated Code Snippets:
```
- week2/app/schemas.py: lines 73-79 (ActionItemList Pydantic structured output schema)
- week2/app/services/extract.py: lines 26-34 (LLM_SYSTEM_PROMPT), lines 50-62 (_deduplicate_items), lines 113-175 (_call_gemini_structured, _call_ollama_structured, extract_action_items_llm)
```

### Exercise 2: Add Unit Tests
Prompt:
```
Expand week2/tests/test_extract.py with unit tests for extract_action_items_llm() covering bullet lists and checkboxes, keyword-prefixed lines (TODO:, Action:, Next:), empty/whitespace inputs (verifying no LLM call is made), case-insensitive deduplication, Ollama provider dispatch, error propagation, and a live Gemini integration test guarded by GEMINI_API_KEY. Also add week2/tests/test_api.py with FastAPI TestClient end-to-end tests backed by an isolated temporary SQLite database.
```

Generated Code Snippets:
```
- week2/tests/test_extract.py: lines 29-167 (7 new unit & live integration tests for extract_action_items_llm)
- week2/tests/test_api.py: lines 1-116 (isolated TestClient fixture and end-to-end tests for frontend, notes CRUD/list, heuristic extraction, LLM extraction, and error handling)
```

### Exercise 3: Refactor Existing Code for Clarity
Prompt:
```
Refactor the week2 backend for production clarity and maintainability:
1. Centralize runtime configuration in week2/app/config.py (Settings dataclass loaded from env).
2. Define strict Pydantic request/response contracts with whitespace validation in week2/app/schemas.py.
3. Refactor week2/app/db.py to use a context manager for get_connection() that enables PRAGMA foreign_keys = ON, commits/rolls back safely, always closes connections, accepts an optional db_path, and returns a boolean from mark_action_item_done() to signal 404s.
4. Update week2/app/main.py to initialize the database via FastAPI's lifespan context manager instead of at import time.
5. Update both routers to use typed schemas and clean HTTP status codes (201, 404, 422, 502, 503).
```

Generated/Modified Code Snippets:
```
- week2/app/config.py: lines 1-39 (Settings dataclass and environment loading)
- week2/app/schemas.py: lines 1-79 (NoteCreate, NoteResponse, ExtractRequest, ExtractedActionItem, ExtractResponse, ActionItemResponse, ActionItemDoneRequest, ActionItemDoneResponse, ActionItemList)
- week2/app/db.py: lines 1-137 (context-managed get_connection, foreign key enforcement, configurable db_path, boolean return on mark_action_item_done)
- week2/app/main.py: lines 1-44 (lifespan DB initialization and Settings integration)
- week2/app/routers/notes.py: lines 1-48 (typed contracts, 201 Created, 404 Not Found)
- week2/app/routers/action_items.py: lines 1-82 (_persist_extracted_items helper, typed contracts, 404/502/503 error mapping)
```


### Exercise 4: Use Agentic Mode to Automate a Small Task
Prompt:
```
1. Add a new POST /action-items/extract-llm endpoint in week2/app/routers/action_items.py backed by extract_action_items_llm(), and add an "Extract LLM" button to week2/frontend/index.html that calls it and renders the checkable action items.
2. Expose GET /notes in week2/app/routers/notes.py to retrieve all saved notes, and add a "List Notes" button to week2/frontend/index.html that fetches and displays them safely with HTML escaping.
```

Generated Code Snippets:
```
- week2/app/routers/action_items.py: lines 40-55 (POST /action-items/extract-llm endpoint)
- week2/app/routers/notes.py: lines 17-24 (GET /notes endpoint)
- week2/frontend/index.html: lines 32-34 ("Extract LLM" and "List Notes" buttons), lines 44-119 (escapeHtml, shared runExtract helper, #extract-llm and #list-notes click handlers)
```


### Exercise 5: Generate a README from the Codebase
Prompt:
```
Introspect the week2/ codebase and generate a well-structured week2/README.md covering the project overview and directory layout, environment setup and server startup instructions (for both Gemini API and Ollama), a complete API endpoint reference with methods/payloads/status codes, and instructions for running pytest and ruff.
```

Generated Code Snippets:
```
- week2/README.md: lines 1-118 (complete generated README covering overview, architecture, setup, API reference, and testing)
```


## SUBMISSION INSTRUCTIONS
1. Hit a `Command (⌘) + F` (or `Ctrl + F`) to find any remaining `TODO`s in this file. If no results are found, congratulations – you've completed all required fields.
2. Make sure you have all changes pushed to your remote repository for grading.
3. Submit via Gradescope.
