# DevPulse v3 — Python stdlib WSGI + SQLite + Server-Side Rendered (SSR) HTML

Zero-framework hypermedia version using Python's standard library `wsgiref`, `sqlite3`, and `html.escape`-protected server-side HTML rendering (Post/Redirect/Get pattern, works with zero client-side JavaScript).

## Prerequisites
- Python 3.12+ (uses only Python stdlib at runtime; `pytest` for tests).

## Environment Variables
- `PORT` (optional): HTTP port (default: `8003`).
- `DEVPULSE_V3_DB` (optional): SQLite file path (default: `week8/v3-python-wsgi-ssr/data/devpulse_v3.db`).

## Run Locally
```bash
python week8/v3-python-wsgi-ssr/app.py
```
Open http://127.0.0.1:8003/.

## Run Tests
```bash
pytest -v week8/v3-python-wsgi-ssr/test_wsgi.py
```

## Notes & Manual Fixes
- Strict `html.escape()` on all interpolated task fields prevents reflected and stored XSS.
- Uses HTTP `303 See Other` Post/Redirect/Get to avoid duplicate form resubmissions on browser reload.
