"""Resilient async GitHub REST API client with validation, backoff, and rate-limit awareness."""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from .config import ServerConfig

logger = logging.getLogger("week3.github_client")

OWNER_REPO_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
VALID_SORTS = {"stars", "forks", "help-wanted-issues", "updated"}
VALID_ISSUE_STATES = {"open", "closed", "all"}


class GitHubAPIError(Exception):
    """Base error raised when an upstream GitHub API request fails."""


class GitHubNotFoundError(GitHubAPIError):
    """Raised when the requested GitHub resource does not exist (HTTP 404)."""


class GitHubRateLimitError(GitHubAPIError):
    """Raised when the GitHub API rate limit is exceeded (HTTP 403/429)."""


class GitHubTimeoutError(GitHubAPIError):
    """Raised when the upstream GitHub API request times out."""


@dataclass(frozen=True)
class RateLimitInfo:
    """Rate-limit metadata parsed from GitHub response headers."""

    limit: int | None
    remaining: int | None
    reset_iso: str | None
    warning: str | None = None


def validate_identifier(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned or not OWNER_REPO_PATTERN.match(cleaned):
        raise ValueError(
            f"Invalid {field_name} '{value}'. Must be 1-100 alphanumeric, '.', '_', or '-' characters."
        )
    return cleaned


def _parse_rate_limit(headers: httpx.Headers, warn_threshold: int) -> RateLimitInfo:
    raw_limit = headers.get("x-ratelimit-limit")
    raw_remaining = headers.get("x-ratelimit-remaining")
    raw_reset = headers.get("x-ratelimit-reset")

    limit = int(raw_limit) if raw_limit and raw_limit.isdigit() else None
    remaining = int(raw_remaining) if raw_remaining and raw_remaining.isdigit() else None
    reset_iso: str | None = None
    if raw_reset and raw_reset.isdigit():
        reset_iso = datetime.fromtimestamp(int(raw_reset), tz=UTC).isoformat()

    warning: str | None = None
    if remaining is not None and remaining <= warn_threshold:
        warning = (
            f"GitHub API rate limit is low ({remaining}/{limit} remaining; "
            f"resets at {reset_iso or 'unknown'}). Consider setting GITHUB_TOKEN."
        )
        logger.warning(warning)

    return RateLimitInfo(limit=limit, remaining=remaining, reset_iso=reset_iso, warning=warning)


class GitHubClient:
    """Async HTTP client wrapping the GitHub REST API v3."""

    def __init__(
        self,
        config: ServerConfig | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config or ServerConfig.from_env()
        self._transport = transport

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "cs146s-week3-github-explorer-mcp/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.config.github_token:
            headers["Authorization"] = f"Bearer {self.config.github_token}"
        return headers

    async def _request_json(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> tuple[Any, RateLimitInfo]:
        url = f"{self.config.github_api_base_url}{path}"
        last_error: Exception | None = None

        async with httpx.AsyncClient(
            timeout=self.config.http_timeout_seconds,
            headers=self._build_headers(),
            transport=self._transport,
        ) as client:
            for attempt in range(self.config.max_retries + 1):
                try:
                    response = await client.request(method, url, params=params)
                except httpx.TimeoutException as exc:
                    last_error = GitHubTimeoutError(
                        f"GitHub API timed out after {self.config.http_timeout_seconds}s on {path}"
                    )
                    if attempt < self.config.max_retries:
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    raise last_error from exc
                except httpx.HTTPError as exc:
                    raise GitHubAPIError(f"Network error contacting GitHub API: {exc}") from exc

                rate_info = _parse_rate_limit(
                    response.headers, self.config.rate_limit_warning_threshold
                )

                if response.status_code == 404:
                    raise GitHubNotFoundError(f"GitHub resource not found: {path}")

                if response.status_code == 429 or (
                    response.status_code == 403 and rate_info.remaining == 0
                ):
                    retry_after = response.headers.get("retry-after")
                    if attempt < self.config.max_retries and retry_after and retry_after.isdigit():
                        delay = min(int(retry_after), 5)
                        logger.warning("Rate limited (HTTP %s); retrying in %ss", response.status_code, delay)
                        await asyncio.sleep(delay)
                        continue
                    raise GitHubRateLimitError(
                        "GitHub API rate limit exceeded. "
                        f"Resets at {rate_info.reset_iso or 'soon'}. Set GITHUB_TOKEN for higher limits."
                    )

                if response.status_code >= 500:
                    last_error = GitHubAPIError(
                        f"GitHub API server error ({response.status_code}) on {path}"
                    )
                    if attempt < self.config.max_retries:
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    raise last_error

                if response.status_code >= 400:
                    detail = response.text[:200]
                    raise GitHubAPIError(
                        f"GitHub API request failed with HTTP {response.status_code}: {detail}"
                    )

                return response.json(), rate_info

        raise last_error or GitHubAPIError("Unknown GitHub API failure")

    async def search_repositories(
        self,
        query: str,
        language: str | None = None,
        sort: str = "stars",
        limit: int = 5,
    ) -> dict[str, Any]:
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("query must not be empty")
        if sort not in VALID_SORTS:
            raise ValueError(f"sort must be one of {sorted(VALID_SORTS)}")
        bounded_limit = max(1, min(limit, 20))

        full_query = f"{cleaned_query} language:{language.strip()}" if language and language.strip() else cleaned_query
        data, rate_info = await self._request_json(
            "GET",
            "/search/repositories",
            params={"q": full_query, "sort": sort, "order": "desc", "per_page": bounded_limit},
        )
        items = [
            {
                "full_name": repo.get("full_name"),
                "description": repo.get("description") or "",
                "stars": repo.get("stargazers_count", 0),
                "forks": repo.get("forks_count", 0),
                "language": repo.get("language"),
                "open_issues": repo.get("open_issues_count", 0),
                "url": repo.get("html_url"),
            }
            for repo in data.get("items", [])[:bounded_limit]
        ]
        result: dict[str, Any] = {
            "query": full_query,
            "total_count": data.get("total_count", len(items)),
            "returned_count": len(items),
            "repositories": items,
        }
        if rate_info.warning:
            result["rate_limit_warning"] = rate_info.warning
        return result

    async def get_repository_info(self, owner: str, repo: str) -> dict[str, Any]:
        clean_owner = validate_identifier(owner, "owner")
        clean_repo = validate_identifier(repo, "repo")
        data, rate_info = await self._request_json("GET", f"/repos/{clean_owner}/{clean_repo}")
        result: dict[str, Any] = {
            "full_name": data.get("full_name"),
            "description": data.get("description") or "",
            "default_branch": data.get("default_branch"),
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "open_issues": data.get("open_issues_count", 0),
            "language": data.get("language"),
            "license": (data.get("license") or {}).get("spdx_id"),
            "topics": data.get("topics", []),
            "updated_at": data.get("updated_at"),
            "url": data.get("html_url"),
        }
        if rate_info.warning:
            result["rate_limit_warning"] = rate_info.warning
        return result

    async def list_repository_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        labels: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        clean_owner = validate_identifier(owner, "owner")
        clean_repo = validate_identifier(repo, "repo")
        if state not in VALID_ISSUE_STATES:
            raise ValueError(f"state must be one of {sorted(VALID_ISSUE_STATES)}")
        bounded_limit = max(1, min(limit, 30))

        params: dict[str, Any] = {"state": state, "per_page": bounded_limit}
        if labels and labels.strip():
            params["labels"] = labels.strip()

        raw_items, rate_info = await self._request_json(
            "GET", f"/repos/{clean_owner}/{clean_repo}/issues", params=params
        )
        # GitHub's /issues endpoint also includes PRs; filter to pure issues
        issues = [
            {
                "number": item.get("number"),
                "title": item.get("title"),
                "state": item.get("state"),
                "author": (item.get("user") or {}).get("login"),
                "labels": [lbl.get("name") for lbl in item.get("labels", []) if isinstance(lbl, dict)],
                "comments": item.get("comments", 0),
                "created_at": item.get("created_at"),
                "url": item.get("html_url"),
            }
            for item in raw_items
            if "pull_request" not in item
        ]
        result: dict[str, Any] = {
            "repository": f"{clean_owner}/{clean_repo}",
            "state": state,
            "count": len(issues),
            "issues": issues,
        }
        if rate_info.warning:
            result["rate_limit_warning"] = rate_info.warning
        return result

    async def get_issue_details(self, owner: str, repo: str, issue_number: int) -> dict[str, Any]:
        clean_owner = validate_identifier(owner, "owner")
        clean_repo = validate_identifier(repo, "repo")
        if issue_number <= 0:
            raise ValueError("issue_number must be a positive integer")

        issue_data, rate_info = await self._request_json(
            "GET", f"/repos/{clean_owner}/{clean_repo}/issues/{issue_number}"
        )
        comments_data, _ = await self._request_json(
            "GET",
            f"/repos/{clean_owner}/{clean_repo}/issues/{issue_number}/comments",
            params={"per_page": 10},
        )
        comments = [
            {
                "author": (c.get("user") or {}).get("login"),
                "created_at": c.get("created_at"),
                "body": (c.get("body") or "")[:1000],
            }
            for c in comments_data
        ]
        result: dict[str, Any] = {
            "repository": f"{clean_owner}/{clean_repo}",
            "number": issue_data.get("number"),
            "title": issue_data.get("title"),
            "state": issue_data.get("state"),
            "author": (issue_data.get("user") or {}).get("login"),
            "labels": [lbl.get("name") for lbl in issue_data.get("labels", []) if isinstance(lbl, dict)],
            "body": (issue_data.get("body") or "")[:4000],
            "created_at": issue_data.get("created_at"),
            "updated_at": issue_data.get("updated_at"),
            "comments_count": issue_data.get("comments", len(comments)),
            "recent_comments": comments,
            "url": issue_data.get("html_url"),
        }
        if rate_info.warning:
            result["rate_limit_warning"] = rate_info.warning
        return result

    async def get_rate_limit(self) -> dict[str, Any]:
        data, _ = await self._request_json("GET", "/rate_limit")
        core = (data.get("resources") or {}).get("core") or {}
        search = (data.get("resources") or {}).get("search") or {}
        return {
            "core": {
                "limit": core.get("limit"),
                "remaining": core.get("remaining"),
                "reset": datetime.fromtimestamp(core["reset"], tz=UTC).isoformat()
                if core.get("reset")
                else None,
            },
            "search": {
                "limit": search.get("limit"),
                "remaining": search.get("remaining"),
                "reset": datetime.fromtimestamp(search["reset"], tz=UTC).isoformat()
                if search.get("reset")
                else None,
            },
        }
