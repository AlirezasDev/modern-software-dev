# Week 8 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## Instructions

Fill out all of the `TODO`s in this file.

## Submission Details

Name: **Alireza Sepehri** \
SUNet ID: **N/A (Independent / IUST)** \
Citations: **FastAPI & Pydantic v2 docs, Node.js ESM `node:http` & `node:test` docs, Python PEP 3333 WSGI (`wsgiref`) & `sqlite3` docs, Bolt.new documentation**

This assignment took me about **2** hours to do.


## App Concept
```
DevPulse — Developer Task & Knowledge Command Center.

A focused full-stack productivity app where developers can manage engineering tasks and notes with:
- Full CRUD (Create, Read, Update status/priority/notes, Delete) on tasks.
- Persistent storage across restarts.
- Search by keyword (title & notes) plus filtering by status (open/done) and priority (low/medium/high).
- Live summary counters (total, open, done).
- Input validation (rejecting empty/whitespace titles and invalid enums) and clear error handling (400/404/422).
- XSS-safe UI rendering across all flows.
```


## Version #1 Description
```
APP DETAILS:
===============
Folder name: week8/v1-fastapi-sqlite-vanilla
AI app generation platform: Antigravity (Gemini)
Tech Stack: Python 3.12 + FastAPI + SQLite + Vanilla HTML/CSS/JS
Persistence: SQLite database (data/devpulse.db, overridable via DEVPULSE_V1_DB)
Frameworks/Libraries Used: fastapi, uvicorn, pydantic v2, sqlite3 (stdlib), pytest, httpx
(Optional but recommended) Screenshots of core flows: Verified via automated TestClient suite (week8/v1-fastapi-sqlite-vanilla/test_app.py) and live OpenAPI docs at /docs.

REFLECTIONS:
===============
a. Issues encountered per stack and how you resolved them:
   - Hyphenated directory name prevented relative imports during pytest collection; resolved using importlib.util.spec_from_file_location and registering the module in sys.modules before exec_module so Pydantic v2 resolves forward references cleanly.
   - Replaced module-level DB init with FastAPI lifespan so tests can monkeypatch DB_PATH safely.

b. Prompting (e.g. what required additional guidance; what worked poorly/well):
   - Specifying the exact Pydantic models, Literal enums (Priority, TaskStatus), HTTP status codes (201/204/404/422), and XSS-safe textContent DOM rendering up front produced clean, lint-passing code on the first pass.

c. Approximate time-to-first-run and time-to-feature metrics:
   - Time-to-first-run: ~5 minutes.
   - Time-to-feature (full CRUD + search/filters + stats + pytest): ~15 minutes.
```

## Version #2 Description
```
APP DETAILS:
===============
Folder name: week8/v2-node-http-json-spa
AI app generation platform: Bolt.new-style prompt / Antigravity (Gemini)
Tech Stack: Node.js 20+ (ESM native node:http) + JSON File Persistence + Single-Page App (HTML/CSS/JS)
Persistence: Atomic JSON file store (data/tasks.json via writeFile to .tmp + rename, overridable via DEVPULSE_V2_DATA)
Frameworks/Libraries Used: Zero external runtime dependencies (Node.js native node:http, node:fs/promises, node:test, node:assert/strict)
(Optional but recommended) Screenshots of core flows: Verified via Node built-in test runner (`npm test` -> pass 1, fail 0 in 170ms).

REFLECTIONS:
===============
a. Issues encountered per stack and how you resolved them:
   - Naive fs.writeFile risks corrupting tasks.json on concurrent writes or abrupt exits; replaced with atomic temp-file + rename writes.
   - Explicit JSON body parsing error handling added to return HTTP 400 on malformed JSON instead of crashing the request handler.

b. Prompting (e.g. what required additional guidance; what worked poorly/well):
   - Explicitly requesting zero external npm dependencies and a createApp({ dataFile }) factory made the Node server both instantaneously runnable and trivially testable on ephemeral ports (listen(0)).

c. Approximate time-to-first-run and time-to-feature metrics:
   - Time-to-first-run: ~3 minutes (no npm install wait).
   - Time-to-feature (full CRUD + search/filters + stats + node:test): ~15 minutes.
```

## Version #3 Description
```
APP DETAILS:
===============
Folder name: week8/v3-python-wsgi-ssr
AI app generation platform: Antigravity (Gemini)
Tech Stack: Python 3.12 stdlib WSGI (wsgiref) + SQLite + Server-Side Rendered (SSR) HTML
Persistence: SQLite database (data/devpulse_v3.db, overridable via DEVPULSE_V3_DB)
Frameworks/Libraries Used: Zero external runtime dependencies (Python stdlib wsgiref, sqlite3, html, urllib.parse); pytest for testing
(Optional but recommended) Screenshots of core flows: Verified via automated WSGI test suite (week8/v3-python-wsgi-ssr/test_wsgi.py) including explicit XSS escaping assertions.

REFLECTIONS:
===============
a. Issues encountered per stack and how you resolved them:
   - Server-rendered HTML is directly vulnerable to reflected/stored XSS if task titles or error strings are interpolated raw; wrapped every dynamic value in html.escape() and verified with a <script>alert(1)</script> regression test.
   - Used HTTP 303 See Other (Post/Redirect/Get) after mutations so browser refreshes never resubmit POST forms.

b. Prompting (e.g. what required additional guidance; what worked poorly/well):
   - Separating TaskStore (SQLite persistence) from create_wsgi_app() (HTTP routing + SSR rendering) kept the stdlib WSGI app clean, readable, and testable without starting a network socket.

c. Approximate time-to-first-run and time-to-feature metrics:
   - Time-to-first-run: ~4 minutes.
   - Time-to-feature (full SSR CRUD + search/filter + PRG redirects + XSS tests): ~15 minutes.
```
