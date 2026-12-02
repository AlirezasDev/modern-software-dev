"""Fall 2026 Week 2 — Agent-Ergonomic GitHub Issues MCP Server (STDIO).

Run with:
    python -m week2.server
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from .github_api import AgentStructuredError, GitHubOAuthClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
    force=True,
)


def _dump(payload: dict) -> str:
    return json.dumps(payload, indent=2)


def create_server(client: GitHubOAuthClient | None = None) -> FastMCP:
    gh = client or GitHubOAuthClient()

    mcp = FastMCP(
        name="github-issues-oauth",
        instructions=(
            "Workflow for GitHub issue triage and commenting:\n"
            "1. Call `search_repositories` to discover `owner` and `repo`.\n"
            "2. Pass `owner` and `repo` into `list_issues` to obtain `issue_number` values.\n"
            "3. Call `get_issue` with `owner`, `repo`, and `issue_number` before replying.\n"
            "4. Call `create_issue_comment` with `dry_run=true` (the default) to preview, "
            "and only pass `dry_run=false` after verifying the target and text.\n"
            "If any tool returns `ok: false`, inspect `retryable` and `action` before retrying."
        ),
    )

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=True,
        )
    )
    async def search_repositories(
        query: Annotated[str, Field(min_length=1, max_length=200, description="Keywords to search GitHub repositories.")],
        language: Annotated[str | None, Field(default=None, description="Optional language filter, e.g. 'python'.")] = None,
        sort: Literal["stars", "forks", "updated"] = "stars",
        limit: Annotated[int, Field(default=5, ge=1, le=20, description="Max repositories to return (1-20).")] = 5,
    ) -> str:
        """Search public GitHub repositories and return shaped `owner` and `repo` identifiers.

        Use the returned `owner` and `repo` fields directly as inputs to `list_issues` and `get_issue`.
        """
        try:
            return _dump(await gh.search_repositories(query=query, language=language, sort=sort, limit=limit))
        except AgentStructuredError as exc:
            return _dump(exc.to_dict())

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=True,
        )
    )
    async def list_issues(
        owner: Annotated[str, Field(min_length=1, max_length=100, description="Repository owner from `search_repositories`.")],
        repo: Annotated[str, Field(min_length=1, max_length=100, description="Repository name from `search_repositories`.")],
        state: Literal["open", "closed", "all"] = "open",
        label: Annotated[str | None, Field(default=None, description="Optional single label name filter, e.g. 'bug'.")] = None,
        limit: Annotated[int, Field(default=10, ge=1, le=30, description="Max issues to return (1-30).")] = 10,
    ) -> str:
        """List non-PR issues for a repository and return each issue's `issue_number`.

        Pass `owner`, `repo`, and an `issue_number` from this output into `get_issue` or `create_issue_comment`.
        """
        try:
            return _dump(await gh.list_issues(owner=owner, repo=repo, state=state, label=label, limit=limit))
        except AgentStructuredError as exc:
            return _dump(exc.to_dict())

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=True,
        )
    )
    async def get_issue(
        owner: Annotated[str, Field(min_length=1, max_length=100, description="Repository owner from `search_repositories`.")],
        repo: Annotated[str, Field(min_length=1, max_length=100, description="Repository name from `search_repositories`.")],
        issue_number: Annotated[int, Field(ge=1, description="Numeric `issue_number` returned by `list_issues`.")],
    ) -> str:
        """Read full details and the 5 most recent comments for a specific GitHub issue.

        Call this with `issue_number` from `list_issues` before composing a reply via `create_issue_comment`.
        """
        try:
            return _dump(await gh.get_issue(owner=owner, repo=repo, issue_number=issue_number))
        except AgentStructuredError as exc:
            return _dump(exc.to_dict())

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=False,
            openWorldHint=True,
        )
    )
    async def create_issue_comment(
        owner: Annotated[str, Field(min_length=1, max_length=100, description="Repository owner from `search_repositories`.")],
        repo: Annotated[str, Field(min_length=1, max_length=100, description="Repository name from `search_repositories`.")],
        issue_number: Annotated[int, Field(ge=1, description="Numeric `issue_number` from `list_issues`.")],
        body: Annotated[str, Field(min_length=1, max_length=4000, description="Markdown comment body to post.")],
        dry_run: Annotated[
            bool,
            Field(
                default=True,
                description="Safety brake: defaults to true (returns preview without posting). Pass false only to commit.",
            ),
        ] = True,
    ) -> str:
        """Post a comment on a GitHub issue (requires OAuth `public_repo` scope when `dry_run=false`).

        Defaults to `dry_run=true` as a safety brake so you can preview the exact target and Markdown body
        before mutating GitHub state. Pass `dry_run=false` only after confirming the preview.
        """
        try:
            return _dump(
                await gh.create_issue_comment(
                    owner=owner,
                    repo=repo,
                    issue_number=issue_number,
                    body=body,
                    dry_run=dry_run,
                )
            )
        except AgentStructuredError as exc:
            return _dump(exc.to_dict())

    return mcp


def main() -> None:
    server = create_server()
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
