---
description: Run pytest, ruff, and black checks on week4 (or a specific test path) and summarize any issues.
argument-hint: "[optional pytest path or -k filter]"
---

# /test-and-lint

Run the full verification gate for the Week 4 application.

## Steps
1. Change working directory to `week4/` and run:
   - `PYTHONPATH=. pytest -v backend/tests $ARGUMENTS`
2. Run static analysis and formatting checks:
   - `ruff check backend`
   - `black --check backend`
3. Output a concise report:
   - Total tests passed / failed / skipped.
   - Any lint or formatting violations with exact file and line numbers.
   - If any check fails, propose the minimal fix and stop before committing.
