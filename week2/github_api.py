"""Shaped, agent-ergonomic async GitHub REST API client backed by OAuthTokenManager."""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from .oauth import OAuthReauthRequiredError, OAuthTokenManager

logger = logging.getLogger("week2.github_api")

IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")


class AgentStructuredError(Exception):
    """Error carrying structured retry semantics for MCP tool responses."""

    def __init__(
        self,
        error_code: str,
        message: str,
        *,
        retryable: bool,
        action: str,
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.retryable = retryable
        self.action = action
        self.retry_after_seconds = retry_after_seconds

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": False,
            "error_code": self.error_code,
            "retryable": self.retryable,
            "message": self.message,
            "action": self.action,
        }
        if self.retry_after_seconds is not None:
            payload["retry_after_seconds"] = self.retry_after_seconds
        return payload


def _validate_slug(value: str, field: str) -> str:
    cleaned = value.strip()
    if not cleaned or not IDENTIFIER_RE.match(cleaned):
        raise AgentStructuredError(
            "validation_error",
            f"Invalid {field} '{value}'.",
            retryable=False,
            action=f"Pass a valid GitHub {field} (alphanumeric, '.', '_', '-'), e.g. from `search_repositories`.",
        )
    return cleaned


class GitHubOAuthClient:
    """Wraps GitHub REST API v3 with OAuth refresh and shaped agent responses."""

    def __init__(
        self,
        token_manager: OAuthTokenManager | None = None,
        base_url: str = "https://api.github.com",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.token_manager = token_manager or OAuthTokenManager()
        self.base_url = base_url.rstrip("/")
        self._transport = transport

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        require_auth: bool = False,
    ) -> Any:
        try:
            access_token = await self.token_manager.get_valid_access_token(require_auth=require_auth)
        except OAuthReauthRequiredError as exc:
            raise AgentStructuredError(
                "auth_expired",
                str(exc),
                retryable=False,
                action="Do not retry. Ask the user to run `python -m week2.oauth login` in a terminal to re-authenticate.",
            ) from exc

        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "cs146s-fall2026-week2-mcp/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"

        url = f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=15.0, headers=headers, transport=self._transport) as client:
                resp = await client.request(method, url, params=params, json=json_body)
        except httpx.TimeoutException as exc:
            raise AgentStructuredError(
                "upstream_timeout",
                f"GitHub API timed out on {method} {path}.",
                retryable=True,
                retry_after_seconds=5,
                action="Transient network timeout; safe to retry once after a brief pause.",
            ) from exc
        except httpx.HTTPError as exc:
            raise AgentStructuredError(
                "network_error",
                f"Network error contacting GitHub: {exc}",
                retryable=True,
                retry_after_seconds=5,
                action="Check connectivity and retry once.",
            ) from exc

        if resp.status_code == 401:
            # Token died mid-session: invalidate cached token, never open a browser
            self.token_manager.invalidate_token()
            raise AgentStructuredError(
                "auth_expired",
                "GitHub rejected the OAuth token (HTTP 401 Unauthorized).",
                retryable=False,
                action="Do not retry. Tell the user their OAuth session expired and to run `python -m week2.oauth login`.",
            )

        if resp.status_code == 404:
            raise AgentStructuredError(
                "not_found",
                f"GitHub resource not found at {path}.",
                retryable=False,
                action="Do not retry with the same IDs. Verify owner/repo via `search_repositories` or issue_number via `list_issues`.",
            )

        if resp.status_code in (403, 429) and resp.headers.get("x-ratelimit-remaining") == "0":
            retry_after = resp.headers.get("retry-after")
            wait_s = int(retry_after) if retry_after and retry_after.isdigit() else 60
            raise AgentStructuredError(
                "rate_limited",
                "GitHub API rate limit exceeded.",
                retryable=True,
                retry_after_seconds=wait_s,
                action=f"Wait {wait_s}s before retrying, or authenticate via `python -m week2.oauth login` for 5,000 req/hr.",
            )

        if resp.status_code >= 500:
            raise AgentStructuredError(
                "upstream_server_error",
                f"GitHub returned HTTP {resp.status_code}.",
                retryable=True,
                retry_after_seconds=10,
                action="Transient upstream error; safe to retry after 10 seconds.",
            )

        if resp.status_code >= 400:
            raise AgentStructuredError(
                "upstream_client_error",
                f"GitHub rejected request (HTTP {resp.status_code}): {resp.text[:200]}",
                retryable=False,
                action="Inspect the error message and fix parameters before retrying.",
            )

        return resp.json()

    async def search_repositories(
        self,
        query: str,
        language: str | None = None,
        sort: str = "stars",
        limit: int = 5,
    ) -> dict[str, Any]:
        clean_q = query.strip()
        if not clean_q:
            raise AgentStructuredError(
                "validation_error",
                "query must not be empty.",
                retryable=False,
                action="Provide at least one search keyword.",
            )
        full_q = f"{clean_q} language:{language.strip()}" if language and language.strip() else clean_q
        data = await self._request(
            "GET",
            "/search/repositories",
            params={"q": full_q, "sort": sort, "order": "desc", "per_page": limit},
        )
        # Output shaping: keep only the 6 fields an agent needs to compose into list_issues/get_issue
        repos = []
        for item in data.get("items", [])[:limit]:
            full_name = item.get("full_name", "")
            owner, _, repo = full_name.partition("/")
            repos.append(
                {
                    "owner": owner,
                    "repo": repo,
                    "description": (item.get("description") or "")[:200],
                    "stars": item.get("stargazers_count", 0),
                    "open_issues": item.get("open_issues_count", 0),
                    "url": item.get("html_url"),
                }
            )
        return {"ok": True, "query": full_q, "count": len(repos), "repositories": repos}

    async def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        label: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        c_owner = _validate_slug(owner, "owner")
        c_repo = _validate_slug(repo, "repo")
        params: dict[str, Any] = {"state": state, "per_page": limit}
        if label and label.strip():
            params["labels"] = label.strip()
        raw = await self._request("GET", f"/repos/{c_owner}/{c_repo}/issues", params=params)
        issues = [
            {
                "issue_number": it["number"],
                "title": it["title"],
                "state": it["state"],
                "author": (it.get("user") or {}).get("login"),
                "labels": [lbl["name"] for lbl in it.get("labels", []) if isinstance(lbl, dict)],
                "comments": it.get("comments", 0),
            }
            for it in raw
            if "pull_request" not in it
        ]
        return {
            "ok": True,
            "owner": c_owner,
            "repo": c_repo,
            "state": state,
            "count": len(issues),
            "issues": issues,
        }

    async def get_issue(self, owner: str, repo: str, issue_number: int) -> dict[str, Any]:
        c_owner = _validate_slug(owner, "owner")
        c_repo = _validate_slug(repo, "repo")
        issue = await self._request("GET", f"/repos/{c_owner}/{c_repo}/issues/{issue_number}")
        comments_raw = await self._request(
            "GET",
            f"/repos/{c_owner}/{c_repo}/issues/{issue_number}/comments",
            params={"per_page": 5},
        )
        return {
            "ok": True,
            "owner": c_owner,
            "repo": c_repo,
            "issue_number": issue["number"],
            "title": issue["title"],
            "state": issue["state"],
            "author": (issue.get("user") or {}).get("login"),
            "labels": [lbl["name"] for lbl in issue.get("labels", []) if isinstance(lbl, dict)],
            "body_excerpt": (issue.get("body") or "")[:2000],
            "recent_comments": [
                {
                    "author": (c.get("user") or {}).get("login"),
                    "body": (c.get("body") or "")[:500],
                }
                for c in comments_raw
            ],
            "url": issue.get("html_url"),
        }

    async def create_issue_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
        *,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        c_owner = _validate_slug(owner, "owner")
        c_repo = _validate_slug(repo, "repo")
        clean_body = body.strip()
        if not clean_body:
            raise AgentStructuredError(
                "validation_error",
                "Comment body must not be empty.",
                retryable=False,
                action="Provide non-empty Markdown text for the comment.",
            )

        # Write-tool brake: preview by default until caller explicitly passes dry_run=False
        if dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "preview": {
                    "target": f"{c_owner}/{c_repo}#{issue_number}",
                    "body": clean_body,
                },
                "next_step": "Review the preview with the user, then call `create_issue_comment` again with dry_run=false to post.",
            }

        created = await self._request(
            "POST",
            f"/repos/{c_owner}/{c_repo}/issues/{issue_number}/comments",
            json_body={"body": clean_body},
            require_auth=True,
        )
        return {
            "ok": True,
            "dry_run": False,
            "comment_id": created.get("id"),
            "url": created.get("html_url"),
            "target": f"{c_owner}/{c_repo}#{issue_number}",
        }
