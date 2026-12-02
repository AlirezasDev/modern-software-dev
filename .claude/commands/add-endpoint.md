---
description: TDD workflow to add or extend a FastAPI endpoint in week4 with schemas, tests, frontend wiring, and docs sync.
argument-hint: "<endpoint specification, e.g. PUT /notes/{id} to update title and content>"
---

# /add-endpoint

Implement a new or updated endpoint in `week4/` following strict test-driven development.

## Steps
1. **Contract first**: Define or update Pydantic request/response schemas in `week4/backend/app/schemas.py` with input validation.
2. **Red phase**: Add failing tests in `week4/backend/tests/` covering success, validation error (422), and not-found (404) cases. Run `pytest` to confirm failure.
3. **Green phase**: Implement the route in `week4/backend/app/routers/` (and service logic in `services/` if needed).
4. **Frontend wiring**: Update `week4/frontend/index.html` and `week4/frontend/app.js` if the endpoint is user-facing.
5. **Verify & sync**: Run `/test-and-lint` and `/docs-sync`.
