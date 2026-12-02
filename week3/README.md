# Week 3 — GitHub Explorer Custom MCP Server (Fall 2025)

A custom **Model Context Protocol (MCP)** server wrapping the **GitHub REST API v3** (`https://api.github.com`), implementing:
- **4 typed MCP Tools** (`search_repositories`, `get_repository_info`, `list_repository_issues`, `get_issue_details`)
- **2 MCP Resources** (`github://rate-limit`, `github://repo/{owner}/{repo}/summary`)
- **2 MCP Prompts** (`triage_issue`, `repo_health_review`)
- **Resilience**: strict input validation, `stderr`-only logging, request timeouts, exponential backoff on 5xx/429 responses, and GitHub rate-limit header awareness
- **Dual Transport + Auth (Extra Credit)**:
  - **Local STDIO transport** (for Claude Desktop, Cursor, or MCP Inspector)
  - **Remote Streamable HTTP transport** with **Bearer Token + Audience Authentication** (`BearerAuthMiddleware`, RFC 9728 `WWW-Authenticate` header, never forwarding client MCP tokens to GitHub)

---

## External API Endpoints Used

Base URL: `https://api.github.com` (overridable via `GITHUB_API_BASE_URL`)

| Endpoint | Used By | Purpose |
|---|---|---|
| `GET /search/repositories` | `search_repositories` | Search repositories by keyword, language, and sort order |
| `GET /repos/{owner}/{repo}` | `get_repository_info`, `github://repo/{owner}/{repo}/summary` | Fetch repository metadata, stars, forks, license, and topics |
| `GET /repos/{owner}/{repo}/issues` | `list_repository_issues` | List open/closed issues (automatically excluding PRs) |
| `GET /repos/{owner}/{repo}/issues/{number}` + `/comments` | `get_issue_details` | Fetch full issue body and recent discussion comments |
| `GET /rate_limit` | `github://rate-limit` | Inspect remaining GitHub core and search API quota |

---

## Prerequisites & Setup

1. Python 3.12+ with dependencies installed (including `mcp>=1.9.0`, `httpx`, `uvicorn`, `python-dotenv`):
   ```bash
   uv venv --python 3.12 .venv
   uv pip install --python .venv/Scripts/python.exe "mcp>=1.9.0" httpx uvicorn python-dotenv pytest ruff
   ```
2. Optional environment variables (can be placed in `.env` at repository root):

| Variable | Required | Default | Description |
|---|---|---|---|
| `GITHUB_TOKEN` | No | *(none)* | GitHub Personal Access Token to raise rate limit from 60 to 5,000 req/hr |
| `GITHUB_API_BASE_URL` | No | `https://api.github.com` | Override upstream GitHub API URL |
| `HTTP_TIMEOUT_SECONDS` | No | `15.0` | Upstream HTTP timeout in seconds |
| `MAX_RETRIES` | No | `2` | Retry count on transient timeouts / 5xx / 429 |
| `MCP_API_KEY` | For HTTP auth | *(none)* | Bearer token required by clients connecting to Streamable HTTP |
| `MCP_EXPECTED_AUDIENCE` | Optional | *(none)* | Expected `X-MCP-Audience` header value for audience validation |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity (strictly emitted to `stderr`) |

---

## Running the Server

### Mode 1: Local STDIO Transport (Default)

```bash
python -m week3.server.main --transport stdio
```

#### Claude Desktop / Cursor MCP Client Configuration

Add to `claude_desktop_config.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "github-explorer": {
      "command": "D:/IUST/The Modern Software Developer/.venv/Scripts/python.exe",
      "args": ["-m", "week3.server.main", "--transport", "stdio"],
      "cwd": "D:/IUST/The Modern Software Developer",
      "env": {
        "GITHUB_TOKEN": "ghp_optional_token_here",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

### Mode 2: Remote Streamable HTTP Transport (with Bearer Auth)

```bash
MCP_API_KEY="my-secret-mcp-token" \
MCP_EXPECTED_AUDIENCE="https://mcp.example.com" \
python -m week3.server.main --transport streamable-http --host 127.0.0.1 --port 8080
```

- Health probe: `GET http://127.0.0.1:8080/health` (public, returns `{"status": "ok", "server": "github-explorer", "auth_enabled": true}`)
- MCP endpoint: `http://127.0.0.1:8080/mcp` (requires `Authorization: Bearer my-secret-mcp-token` and, if configured, `X-MCP-Audience: https://mcp.example.com`)
- Security guarantee: `BearerAuthMiddleware` strips the client's `Authorization` header before passing requests downstream, so client MCP tokens are never forwarded to GitHub.

---

## Tool Reference

### 1. `search_repositories`
- **Parameters**: `query: str`, `language: str | None = None`, `sort: str = "stars"` (`stars` | `forks` | `help-wanted-issues` | `updated`), `limit: int = 5` (1–20)
- **Example Input**: `{"query": "model context protocol", "language": "python", "limit": 3}`
- **Behavior**: Returns structured JSON with `total_count`, `returned_count`, and `repositories` list (or a helpful message if empty, plus `rate_limit_warning` when remaining quota ≤ 10).

### 2. `get_repository_info`
- **Parameters**: `owner: str`, `repo: str`
- **Example Input**: `{"owner": "mihail911", "repo": "modern-software-dev-assignments"}`
- **Behavior**: Returns `full_name`, `description`, `default_branch`, `stars`, `forks`, `open_issues`, `language`, `license`, `topics`, `updated_at`, and `url`.

### 3. `list_repository_issues`
- **Parameters**: `owner: str`, `repo: str`, `state: str = "open"` (`open` | `closed` | `all`), `labels: str | None = None`, `limit: int = 10` (1–30)
- **Example Input**: `{"owner": "fastapi", "repo": "fastapi", "state": "open", "labels": "bug", "limit": 5}`
- **Behavior**: Returns filtered non-PR issues with `number`, `title`, `state`, `author`, `labels`, `comments`, `created_at`, and `url`.

### 4. `get_issue_details`
- **Parameters**: `owner: str`, `repo: str`, `issue_number: int` (> 0)
- **Example Input**: `{"owner": "fastapi", "repo": "fastapi", "issue_number": 1}`
- **Behavior**: Returns full issue body (truncated safely at 4,000 chars) and up to 10 recent comments.

---

## Example Client Invocation Flow

1. Configure `github-explorer` in Claude Desktop / Cursor (or connect an MCP client to `http://127.0.0.1:8080/mcp` with your Bearer token).
2. Ask the assistant:
   > *"Find the top 3 Python MCP repositories on GitHub, then inspect the metadata and open bug issues for the top result."*
3. The client invokes:
   - `search_repositories(query="mcp", language="python", sort="stars", limit=3)`
   - `get_repository_info(owner="modelcontextprotocol", repo="python-sdk")`
   - `list_repository_issues(owner="modelcontextprotocol", repo="python-sdk", state="open", labels="bug", limit=5)`
4. Or invoke the built-in MCP prompt `repo_health_review(owner="mihail911", repo="modern-software-dev-assignments")` for a guided maintenance review.

---

## Running Tests & Linting

```bash
pytest -v week3/tests
ruff check week3
```
