"""GitHub Explorer MCP Server supporting STDIO and authenticated Streamable HTTP transports.

Usage:
    # Local STDIO transport (for Claude Desktop / Cursor / MCP Inspector)
    python -m week3.server.main --transport stdio

    # Remote Streamable HTTP transport (with optional Bearer auth via MCP_API_KEY)
    python -m week3.server.main --transport streamable-http --host 127.0.0.1 --port 8080
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse
from starlette.routing import Route

from .auth import BearerAuthMiddleware
from .config import ServerConfig
from .github_client import (
    GitHubAPIError,
    GitHubClient,
    GitHubNotFoundError,
    GitHubRateLimitError,
    GitHubTimeoutError,
)


def configure_logging(level_name: str = "INFO") -> None:
    """Configure logging strictly to stderr (required for STDIO MCP servers)."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


logger = logging.getLogger("week3.mcp_server")


def _format_error(exc: Exception) -> str:
    """Return a structured JSON error payload so MCP clients receive actionable messages."""
    if isinstance(exc, ValueError):
        code = "validation_error"
    elif isinstance(exc, GitHubNotFoundError):
        code = "not_found"
    elif isinstance(exc, GitHubRateLimitError):
        code = "rate_limit_exceeded"
    elif isinstance(exc, GitHubTimeoutError):
        code = "upstream_timeout"
    elif isinstance(exc, GitHubAPIError):
        code = "upstream_api_error"
    else:
        code = "internal_error"
    logger.error("Tool error [%s]: %s", code, exc)
    return json.dumps({"error": code, "message": str(exc)}, indent=2)


def create_mcp_server(client: GitHubClient | None = None) -> FastMCP:
    """Create and configure the GitHub Explorer FastMCP server instance."""
    gh = client or GitHubClient()
    mcp = FastMCP(
        name="github-explorer",
        instructions=(
            "Explore public GitHub repositories, inspect metadata, list and filter issues, "
            "and read issue discussions. All errors are returned as structured JSON."
        ),
    )

    # ------------------------------------------------------------------
    # Tools
    # ------------------------------------------------------------------

    @mcp.tool()
    async def search_repositories(
        query: str,
        language: str | None = None,
        sort: str = "stars",
        limit: int = 5,
    ) -> str:
        """Search GitHub repositories by keyword, optional programming language, and sort order.

        Args:
            query: Search keywords (e.g. "fastapi mcp server").
            language: Optional language filter (e.g. "python", "typescript").
            sort: Sort order: "stars", "forks", "help-wanted-issues", or "updated".
            limit: Maximum number of results to return (1-20, default 5).
        """
        try:
            result = await gh.search_repositories(
                query=query, language=language, sort=sort, limit=limit
            )
            if result["returned_count"] == 0:
                result["message"] = f"No repositories matched query '{result['query']}'."
            return json.dumps(result, indent=2)
        except Exception as exc:
            return _format_error(exc)

    @mcp.tool()
    async def get_repository_info(owner: str, repo: str) -> str:
        """Fetch detailed metadata for a GitHub repository (stars, forks, license, topics).

        Args:
            owner: Repository owner or organization (e.g. "mihail911").
            repo: Repository name (e.g. "modern-software-dev-assignments").
        """
        try:
            result = await gh.get_repository_info(owner=owner, repo=repo)
            return json.dumps(result, indent=2)
        except Exception as exc:
            return _format_error(exc)

    @mcp.tool()
    async def list_repository_issues(
        owner: str,
        repo: str,
        state: str = "open",
        labels: str | None = None,
        limit: int = 10,
    ) -> str:
        """List issues (excluding pull requests) for a GitHub repository.

        Args:
            owner: Repository owner or organization.
            repo: Repository name.
            state: Issue state filter: "open", "closed", or "all" (default "open").
            labels: Optional comma-separated label filter (e.g. "bug,help wanted").
            limit: Maximum number of issues to return (1-30, default 10).
        """
        try:
            result = await gh.list_repository_issues(
                owner=owner, repo=repo, state=state, labels=labels, limit=limit
            )
            if result["count"] == 0:
                result["message"] = (
                    f"No {state} issues found in {owner}/{repo}"
                    + (f" matching labels '{labels}'." if labels else ".")
                )
            return json.dumps(result, indent=2)
        except Exception as exc:
            return _format_error(exc)

    @mcp.tool()
    async def get_issue_details(owner: str, repo: str, issue_number: int) -> str:
        """Retrieve a specific GitHub issue's full body, labels, and recent comments.

        Args:
            owner: Repository owner or organization.
            repo: Repository name.
            issue_number: Positive integer issue number.
        """
        try:
            result = await gh.get_issue_details(
                owner=owner, repo=repo, issue_number=issue_number
            )
            return json.dumps(result, indent=2)
        except Exception as exc:
            return _format_error(exc)

    # ------------------------------------------------------------------
    # Resources
    # ------------------------------------------------------------------

    @mcp.resource("github://rate-limit")
    async def rate_limit_resource() -> str:
        """Current GitHub REST API rate-limit status for core and search endpoints."""
        try:
            return json.dumps(await gh.get_rate_limit(), indent=2)
        except Exception as exc:
            return _format_error(exc)

    @mcp.resource("github://repo/{owner}/{repo}/summary")
    async def repo_summary_resource(owner: str, repo: str) -> str:
        """Concise JSON summary of a GitHub repository."""
        try:
            return json.dumps(await gh.get_repository_info(owner=owner, repo=repo), indent=2)
        except Exception as exc:
            return _format_error(exc)

    # ------------------------------------------------------------------
    # Prompts
    # ------------------------------------------------------------------

    @mcp.prompt()
    def triage_issue(owner: str, repo: str, issue_number: int) -> str:
        """Generate a structured engineering triage prompt for a GitHub issue."""
        return (
            f"Use `get_issue_details` for {owner}/{repo}#{issue_number} and `get_repository_info` "
            f"for {owner}/{repo}. Then produce:\n"
            "1. A concise problem summary.\n"
            "2. Likely root cause or missing reproduction details.\n"
            "3. Suggested priority (P0-P3), labels, and concrete next engineering steps."
        )

    @mcp.prompt()
    def repo_health_review(owner: str, repo: str) -> str:
        """Generate a repository health and maintenance review prompt."""
        return (
            f"Use `get_repository_info` and `list_repository_issues` (state='open') for {owner}/{repo}. "
            "Summarize the project's activity, license, open issue backlog themes, and top 3 "
            "recommended maintenance priorities."
        )

    return mcp


def create_http_app(
    config: ServerConfig | None = None,
    client: GitHubClient | None = None,
) -> Any:
    """Build the Streamable HTTP Starlette ASGI app with /health and Bearer auth."""
    cfg = config or ServerConfig.from_env()
    mcp = create_mcp_server(client=client or GitHubClient(config=cfg))
    app = mcp.streamable_http_app()

    async def health(_request: Any) -> JSONResponse:
        return JSONResponse(
            {
                "status": "ok",
                "server": "github-explorer",
                "auth_enabled": bool(cfg.mcp_api_key),
            }
        )

    app.routes.insert(0, Route("/health", health, methods=["GET"]))
    return BearerAuthMiddleware(
        app=app,
        expected_token=cfg.mcp_api_key,
        expected_audience=cfg.mcp_expected_audience,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="GitHub Explorer MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="MCP transport mode (default: stdio).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind host (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8080, help="HTTP bind port (default: 8080).")
    args = parser.parse_args()

    cfg = ServerConfig.from_env()
    configure_logging(cfg.log_level)

    if args.transport == "stdio":
        logger.info("Starting GitHub Explorer MCP server over STDIO")
        mcp = create_mcp_server(client=GitHubClient(config=cfg))
        mcp.run(transport="stdio")
    else:
        import uvicorn

        logger.info(
            "Starting GitHub Explorer MCP server over Streamable HTTP on %s:%s (auth=%s)",
            args.host,
            args.port,
            bool(cfg.mcp_api_key),
        )
        http_app = create_http_app(config=cfg)
        uvicorn.run(http_app, host=args.host, port=args.port, log_level=cfg.log_level.lower())


if __name__ == "__main__":
    main()
