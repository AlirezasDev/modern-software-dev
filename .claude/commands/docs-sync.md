---
description: Introspect FastAPI /openapi.json and sync week4/docs/API.md with zero schema drift.
---

# /docs-sync

Keep `week4/docs/API.md` strictly synchronized with the live FastAPI OpenAPI schema.

## Steps
1. From `week4/`, extract the live OpenAPI JSON using Python (no running server needed):
   ```bash
   PYTHONPATH=. python -c "import json; from fastapi.testclient import TestClient; from backend.app.main import app; print(json.dumps(TestClient(app).get('/openapi.json').json(), indent=2))"
   ```
2. Compare every `(method, path, request_schema, response_schema, status_codes)` in `/openapi.json` against `week4/docs/API.md`.
3. Update `week4/docs/API.md` so every route, query parameter, request body, response model, and error status code matches the implementation exactly.
4. Report a short diff-style summary of added, modified, or removed routes and verify `week4/docs/TASKS.md` reflects current status.
