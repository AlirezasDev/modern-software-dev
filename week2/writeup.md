# Week 2 Write-up

## Part I: The Server

**API chosen**, and why:
> **GitHub REST API v3 with GitHub OAuth 2.0** (`https://api.github.com`). GitHub is a core daily engineering tool with a natural multi-step read→inspect→write workflow (search repos → list issues → read issue + comments → post triage comment), strict rate-limit headers, and full OAuth 2.0 Authorization Code + PKCE support.

**How to run it** (one command):
```
python -m week2.server
```
*(Authenticate once beforehand via `python -m week2.oauth login` to acquire and cache an OAuth token for write calls.)*

| Tool | What it does | Read/Write | Composes with |
|---|---|---|---|
| `search_repositories` | Searches public GitHub repositories and returns shaped `owner`, `repo`, `stars`, `open_issues`, `url`. | Read (`readOnlyHint=True`) | Outputs `owner` and `repo` → `list_issues`, `get_issue` |
| `list_issues` | Lists non-PR issues for `owner`/`repo` (filtered by `state` and optional `label`) and returns `issue_number`. | Read (`readOnlyHint=True`) | Accepts `owner`/`repo` from `search_repositories`; outputs `issue_number` → `get_issue`, `create_issue_comment` |
| `get_issue` | Fetches full issue metadata, truncated body excerpt, and the 5 most recent comments. | Read (`readOnlyHint=True`) | Accepts `owner`, `repo`, `issue_number` from `list_issues` → informs `create_issue_comment` |
| `create_issue_comment` | Previews (`dry_run=True` default) or posts (`dry_run=False`) a Markdown comment on an issue. | Write (`readOnlyHint=False`) | Accepts `owner`, `repo`, `issue_number` from `list_issues` / `get_issue` |


## Part II: Agent Ergonomics

For each, point at the code (`file:line`) and say what it buys.

| Decision | Where | Why |
|---|---|---|
| Schema-level constraint | `week2/server.py:59-61, 80-82, 102, 121-127` | Uses `Literal["stars", "forks", "updated"]`, `Literal["open", "closed", "all"]`, and `Annotated[int/str, Field(ge=1, le=20)]` so invalid enum/range values are rejected in JSON Schema before the tool runs, with zero schema-vs-docstring drift. |
| Output shaping (fields kept vs. dropped) | `week2/github_api.py:187-199, 218-235, 249-265` | Drops 70+ noisy GitHub payload keys (`node_id`, `*_url`, `gravatar_id`, `reactions`, `permissions`), keeps only 6–8 agent-relevant fields, truncates long bodies/comments (`2000`/`500` chars), and filters out PRs from `/issues`. |
| Structured errors (retry vs. don't-retry) | `week2/github_api.py:17-44, 109-160` | Every failure returns structured JSON (`ok: false`, `error_code`, `retryable: true\|false`, `retry_after_seconds`, `action`) so the agent distinguishes non-retryable `not_found`/`validation_error`/`auth_expired` from retryable `rate_limited`/`upstream_timeout`/`upstream_server_error`. |
| Docstring that chains tools together | `week2/server.py:34-43, 62-65, 84-87, 104-107` | `FastMCP(instructions=...)` defines the 4-step workflow, and each tool docstring explicitly states where its arguments come from (e.g. `"Numeric issue_number returned by list_issues"`). |
| Brake on the write tool | `week2/server.py:111-136` & `week2/github_api.py:283-294` | Marks readers with `ToolAnnotations(readOnlyHint=True)` and `create_issue_comment` with `readOnlyHint=False` plus a `dry_run: bool = True` default that returns a preview payload without mutating GitHub until `dry_run=False` is passed explicitly. |

**One thing you changed after watching the agent misuse a tool:**
> When testing `search_repositories`, passing `"modern-software-dev-assignments mihail911"` as a combined free-text `query` returned `count: 0` because GitHub's `/search/repositories` treats space-separated tokens as matching name/description unless an owner qualifier is used, and returning `full_name: "owner/repo"` forced the model to split strings manually before calling `list_issues`. Splitting `full_name` into explicit `owner` and `repo` output fields in `week2/github_api.py:187-194` made chaining into `list_issues(owner, repo)` completely frictionless.


## Part III: OAuth

**Flow**: how a token is obtained, cached, and refreshed:
> Implemented in `week2/oauth.py`:
> 1. **Acquire (`python -m week2.oauth login`)**: Generates a cryptographic `state` and RFC 7636 PKCE (`S256`) `code_verifier`/`code_challenge`, starts a local one-shot callback server at `http://127.0.0.1:8765/callback`, opens GitHub's authorize URL, verifies `state`, and POSTs the authorization `code` + `code_verifier` to `https://github.com/login/oauth/access_token`.
> 2. **Cache**: Persists `OAuthToken` (`access_token`, `refresh_token`, `expires_at`, `scope`) to `~/.config/cs146s-week2-mcp/github_tokens.json` (outside the git repository).
> 3. **Silent refresh**: Before every request, `OAuthTokenManager.get_valid_access_token()` checks `token.is_expired(skew_seconds=60)`. If expired and `refresh_token` is present, it calls `refresh_access_token()` silently over HTTPS and updates the cache on disk—never launching a browser.

**Scopes requested**, and why each is necessary:
> - **`public_repo`** (only scope requested, `week2/oauth.py:31`): Minimum GitHub OAuth scope required to post comments on public repository issues (`POST /repos/{owner}/{repo}/issues/{number}/comments`) without granting access to private repositories, user emails, or org admin controls. Read-only tools work even unauthenticated or with the cached token for higher rate limits.

**Secrets**: what's in env, what's gitignored:
> - **Environment variables** (read in `week2/oauth.py:56-62`): `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, optional `GITHUB_OAUTH_REDIRECT_URI` and `GITHUB_OAUTH_TOKEN_FILE`.
> - **Gitignored** (`.gitignore`): `.env`, `.mcp.json`, `*tokens.json`. Only sanitized `week2/.mcp.json.example` is committed.

**Token dies mid-session**: what the agent sees:
> If GitHub returns HTTP `401` during a tool call (or if silent refresh fails), `GitHubOAuthClient` calls `token_manager.invalidate_token()` without opening a browser and returns:
> ```json
> {
>   "ok": false,
>   "error_code": "auth_expired",
>   "retryable": false,
>   "message": "GitHub rejected the OAuth token (HTTP 401 Unauthorized).",
>   "action": "Do not retry. Tell the user their OAuth session expired and to run `python -m week2.oauth login`."
> }
> ```


## Part IV: Integration

**Registration config** (`.mcp.json.example`) and the client you used:
> Committed at `week2/.mcp.json.example` (compatible with Claude Code, Cursor, and MCP Python `ClientSession` over STDIO via `.venv/Scripts/python.exe -m week2.server`). Tested end-to-end with the official `mcp` Python `ClientSession` over both in-memory JSON-RPC and a real `stdio_client` subprocess.

**End-to-end transcript**: the prompt, the tools that fired with their arguments, the result:
```
Prompt: "Find the top Python FastAPI repository, list its recent issues, inspect issue #12, preview a comment, then post it."

1) Tool call: search_repositories({"query": "fastapi", "language": "python", "limit": 1})
   Result:    {"ok": true, "count": 1, "repositories": [{"owner": "fastapi", "repo": "fastapi", "stars": 80000+, "open_issues": ..., "url": "https://github.com/fastapi/fastapi"}]}

2) Tool call: list_issues({"owner": "fastapi", "repo": "fastapi", "state": "all", "limit": 3})
   Result:    {"ok": true, "owner": "fastapi", "repo": "fastapi", "state": "all", "count": 3, "issues": [{"issue_number": 12, "title": "...", "state": "open", ...}]}

3) Tool call: get_issue({"owner": "mihail911", "repo": "modern-software-dev-assignments", "issue_number": 12})
   Result:    {"ok": true, "issue_number": 12, "title": "Clarify Week 2 OAuth scope", "recent_comments": [{"author": "ta", "body": "Use public_repo for public issue comments."}]}

4) Tool call: create_issue_comment({"owner": "mihail911", "repo": "modern-software-dev-assignments", "issue_number": 12, "body": "Confirmed: `public_repo` works!"})
   Result:    {"ok": true, "dry_run": true, "preview": {"target": "mihail911/modern-software-dev-assignments#12", "body": "Confirmed: `public_repo` works!"}, "next_step": "Review the preview with the user, then call `create_issue_comment` again with dry_run=false to post."}

5) Tool call: create_issue_comment({"owner": "mihail911", "repo": "modern-software-dev-assignments", "issue_number": 12, "body": "Confirmed: `public_repo` works!", "dry_run": false})
   Result:    {"ok": true, "dry_run": false, "comment_id": 9001, "url": "https://github.com/mihail911/modern-software-dev-assignments/issues/12#issuecomment-9001"}
```

**A failure, handled**: what you provoked, what the agent saw, what it did next:
```
Provoked failure 1 (invalid issue_number):
  Call:   get_issue({"owner": "mihail911", "repo": "modern-software-dev-assignments", "issue_number": 9999})
  Output: {"ok": false, "error_code": "not_found", "retryable": false, "message": "GitHub resource not found at /repos/mihail911/modern-software-dev-assignments/issues/9999.", "action": "Do not retry with the same IDs. Verify owner/repo via `search_repositories` or issue_number via `list_issues`."}
  Next:   Agent stops retrying #9999 and calls `list_issues` to fetch valid issue numbers.

Provoked failure 2 (mid-session revoked OAuth token, HTTP 401):
  Call:   create_issue_comment({"owner": "mihail911", "repo": "modern-software-dev-assignments", "issue_number": 12, "body": "Test", "dry_run": false})
  Output: {"ok": false, "error_code": "auth_expired", "retryable": false, "message": "GitHub rejected the OAuth token (HTTP 401 Unauthorized).", "action": "Do not retry. Tell the user their OAuth session expired and to run `python -m week2.oauth login`."}
  Next:   Server invalidated cached token without opening a browser; agent surfaced the exact CLI command to the user.
```

**Protocol-level test**: what it covers and how to run it:
> `week2/tests/test_mcp_protocol.py` runs two real MCP JSON-RPC protocol tests:
> 1. `test_mcp_protocol_tool_composition_brake_and_errors`: Connects an `mcp.ClientSession` to `week2.server` over in-memory streams and verifies `list_tools`, `readOnlyHint` annotations, schema `enum` constraints, 4-tool composition, `dry_run=True` preview vs. `dry_run=False` write, `404` non-retryable error, and mid-session `401` `auth_expired` handling.
> 2. `test_mcp_stdio_subprocess_live_handshake_and_tool_chain`: Spawns `python -m week2.server` as a real STDIO subprocess via `mcp.client.stdio.stdio_client`, executes `initialize` + `list_tools`, and chains live `search_repositories` → `list_issues` against GitHub.
> Run with: `python -m pytest -v week2/tests`


## Submission
1. `Command (⌘) + F` for `TODO`. No results means you're done.
2. Confirm no tokens, client secrets, cached token file, or real `.mcp.json` are committed.
3. Push all changes to your remote repository and submit via Gradescope.
4. Clean up (optional): remove the server from your agent config, delete your cached token, and revoke the OAuth app's access.
