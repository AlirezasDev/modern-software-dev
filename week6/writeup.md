# Week 6 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## Instructions

Fill out all of the `TODO`s in this file.

## Submission Details

Name: **Alireza Sepehri** \
SUNet ID: **N/A (Independent / IUST)** \
Citations: **Semgrep Registry (Python/FastAPI/SQLAlchemy/JavaScript security rules), OWASP Top 10 & CWE Database (CWE-22, CWE-78, CWE-79, CWE-89, CWE-95, CWE-328, CWE-798, CWE-918, CWE-942, CWE-1104), Ruff Bandit (`S`) ruleset**

This assignment took me about **1** hour to do.


## Brief findings overview
> Static security analysis of `week6/` (`backend/`, `frontend/`, and `requirements.txt`) surfaced critical findings across all three AppSec categories:
> - **SAST (Code)**:
>   - **SQL Injection (CWE-89)** in `week6/backend/app/routers/notes.py` (`unsafe_search` interpolating user input `q` directly into `sqlalchemy.text(f"...")`).
>   - **Remote Code Execution / Command Injection / SSRF / Path Traversal / Weak Crypto (CWE-95, CWE-78, CWE-918, CWE-22, CWE-328)** across five unauthenticated `/notes/debug/*` routes (`eval`, `subprocess.run(..., shell=True)`, `urlopen(url)`, `open(path)`, and `hashlib.md5`).
>   - **Stored DOM XSS (CWE-79)** in `week6/frontend/app.js` (`li.innerHTML = \`<strong>\${n.title}</strong>: \${n.content}\``).
>   - **Overly Permissive Credentialed CORS (CWE-942)** in `week6/backend/app/main.py` (`allow_origins=["*"]` combined with `allow_credentials=True`).
>   - **Dynamic Attribute Lookup** on `getattr(Note, sort_field)` / `getattr(ActionItem, sort_field)` without an explicit column allowlist.
> - **Secrets**:
>   - **Hardcoded Stripe-style API token (CWE-798)** in `week6/backend/app/services/extract.py` (`API_TOKEN = "sk_live_51HACKED_..."`).
> - **SCA (Dependencies)**:
>   - **Severely outdated vulnerable packages (CWE-1104)** in `week6/requirements.txt`, including `PyYAML==5.1` (CVE-2020-14343 RCE), `Jinja2==2.10.1` (CVE-2020-28493 / CVE-2024-22195), `requests==2.19.1` (CVE-2018-18074), `Werkzeug==0.14.1`, `fastapi==0.65.2`, `sqlalchemy==1.3.23`, and `pydantic==1.5.1`.
> - **False positives / noisy rules ignored**:
>   - `S101` (`assert` used in `week6/backend/tests/*.py`): expected in `pytest` test files and intentionally ignored outside production `backend/app/`.
>
> All six production vulnerability classes were remediated and locked in with dedicated security regression tests (`week6/backend/tests/test_security.py`), bringing `ruff check --select S week6/backend/app` to **0 findings** and `pytest` to **8/8 passing**.

## Fix #1 — SQL Injection in `/notes/unsafe-search` & Unvalidated Sort Attributes
a. File and line(s)
> `week6/backend/app/routers/notes.py` (lines 69–92 and 26–31) and `week6/backend/app/routers/action_items.py` (lines 26–31)

b. Rule/category Semgrep flagged
> **SAST — SQL Injection (CWE-89)**: `python.sqlalchemy.security.audit.avoid-sqlalchemy-text` / Ruff `S608` (*Possible SQL injection vector through string-based query construction*)

c. Brief risk description
> `unsafe_search()` interpolated the raw query parameter `q` directly into an f-string passed to `sqlalchemy.text()`: `WHERE title LIKE '%{q}%' OR content LIKE '%{q}%'`. An attacker supplying `' OR '1'='1` (or `UNION SELECT ...`) could bypass filtering, exfiltrate arbitrary tables, or corrupt query execution. Additionally, `getattr(Note, sort_field)` allowed arbitrary attribute introspection on the ORM model.

d. Your change (short code diff or explanation, AI coding tool usage)
> Replaced raw SQL string interpolation with a parameterized SQLAlchemy ORM query (`select(Note).where(Note.title.ilike(pattern) | Note.content.ilike(pattern))`) and replaced `getattr()` sorting with an explicit `ALLOWED_SORT_FIELDS` dictionary in both `notes.py` and `action_items.py`:
> ```python
> # Before (vulnerable):
> sql = text(f"SELECT ... FROM notes WHERE title LIKE '%{q}%' OR content LIKE '%{q}%' ...")
> rows = db.execute(sql).all()
>
> # After (parameterized ORM):
> pattern = f"%{q}%"
> stmt = (
>     select(Note)
>     .where((Note.title.ilike(pattern)) | (Note.content.ilike(pattern)))
>     .order_by(desc(Note.created_at))
>     .limit(50)
> )
> rows = db.execute(stmt).scalars().all()
> ```

e. Why this mitigates the issue
> SQLAlchemy binds `pattern` as a typed query parameter (`?`) rather than concatenating SQL syntax, ensuring metacharacters like `'` or `--` are treated strictly as literal data. Verified by `test_search_resists_sql_injection` (`q="' OR '1'='1"` returns `[]`).

## Fix #2 — Removal of Unauthenticated RCE, Command Injection, SSRF, Path Traversal & Weak Hash Debug Endpoints
a. File and line(s)
> `week6/backend/app/routers/notes.py` (former lines 95–131)

b. Rule/category Semgrep flagged
> **SAST — Code Injection / Command Injection / SSRF / Path Traversal / Weak Crypto**:
> - `python.lang.security.audit.eval-detected` (CWE-95)
> - `python.lang.security.audit.subprocess-shell-true` (CWE-78)
> - `python.lang.security.audit.dynamic-urllib-use-detected` (CWE-918)
> - `python.lang.security.insecure-hash-algorithms-md5` / Ruff `S324` (CWE-328)
> - Arbitrary file read via `open(path)` (CWE-22)

c. Brief risk description
> Five unauthenticated `/notes/debug/*` routes exposed direct Python `eval(expr)` execution, arbitrary shell command execution via `subprocess.run(cmd, shell=True)`, arbitrary URL/file fetching via `urlopen(url)`, arbitrary local file reading via `open(path)`, and broken MD5 hashing. Any network caller could achieve full Remote Code Execution (RCE) and host compromise.

d. Your change (short code diff or explanation, AI coding tool usage)
> Completely removed all five unsafe debug routes (`/notes/debug/eval`, `/notes/debug/run`, `/notes/debug/fetch`, `/notes/debug/read`, and `/notes/debug/hash-md5`) from `week6/backend/app/routers/notes.py`, and added `test_dangerous_debug_endpoints_removed` asserting all five return HTTP `404`.

e. Why this mitigates the issue
> Eliminates the entire unauthenticated RCE, SSRF, and arbitrary file-read attack surface at the root rather than attempting brittle input blocklisting around `eval()` or `shell=True`.

## Fix #3 — Stored DOM XSS in Frontend + Hardcoded Secret, Wildcard CORS, and Vulnerable Dependencies
a. File and line(s)
> - **DOM XSS**: `week6/frontend/app.js` (lines 9, 14, 21)
> - **Hardcoded Secret**: `week6/backend/app/services/extract.py` (line 13)
> - **Permissive CORS**: `week6/backend/app/main.py` (lines 22–28)
> - **Vulnerable Dependencies (SCA)**: `week6/requirements.txt` (lines 1–9)

b. Rule/category Semgrep flagged
> - **SAST (JS XSS, CWE-79)**: `javascript.browser.security.insecure-document-method` (`innerHTML` sink with untrusted API data)
> - **Secrets (CWE-798)**: `generic.secrets.security.detected-stripe-api-key` / Ruff `S105`
> - **SAST (CORS, CWE-942)**: `python.fastapi.security.wildcard-cors` (`allow_origins=["*"]` with `allow_credentials=True`)
> - **SCA (CWE-1104)**: Outdated vulnerable packages (`PyYAML==5.1`, `Jinja2==2.10.1`, `requests==2.19.1`, `Werkzeug==0.14.1`, etc.)

c. Brief risk description
> Writing `n.title` and `n.content` into `li.innerHTML` allows any note containing `<img src=x onerror=...>` to execute arbitrary JavaScript in every viewer's browser (Stored XSS). Hardcoding `API_TOKEN` in source leaks credentials via git history; wildcard CORS with `allow_credentials=True` allows cross-origin sites to read authenticated responses; and pinned legacy packages carry known high/critical CVEs (including PyYAML RCE).

d. Your change (short code diff or explanation, AI coding tool usage)
> 1. **Frontend (`week6/frontend/app.js`)**: Replaced `li.innerHTML` with safe DOM APIs:
> ```javascript
> // Before (vulnerable):
> li.innerHTML = `<strong>${n.title}</strong>: ${n.content}`;
>
> // After (XSS-safe):
> const strong = document.createElement('strong');
> strong.textContent = n.title;
> li.appendChild(strong);
> li.appendChild(document.createTextNode(`: ${n.content}`));
> ```
> 2. **Secrets (`week6/backend/app/services/extract.py`)**: Removed hardcoded `API_TOKEN`.
> 3. **CORS (`week6/backend/app/main.py`)**: Restricted `allow_origins` to explicit localhost origins (or `ALLOWED_ORIGINS` env var), set `allow_credentials=False`, and allowlisted methods/headers.
> 4. **Dependencies (`week6/requirements.txt`)**: Upgraded all 9 dependencies to modern patched versions (`fastapi>=0.115.0`, `uvicorn[standard]>=0.30.0`, `sqlalchemy>=2.0.0`, `pydantic>=2.0.0`, `requests>=2.32.3`, `PyYAML>=6.0.2`, `Jinja2>=3.1.5`, `MarkupSafe>=3.0.0`, `Werkzeug>=3.1.0`).

e. Why this mitigates the issue
> Using `textContent` and `createTextNode()` guarantees the browser treats note titles and bodies purely as literal text, never executable HTML/JS. Removing the hardcoded secret prevents credential exposure in source control; explicit CORS origin allowlisting blocks untrusted cross-origin callers (verified by `test_cors_blocks_untrusted_origin_and_allows_localhost`); and upgrading `requirements.txt` resolves all known CVEs in the dependency tree.
