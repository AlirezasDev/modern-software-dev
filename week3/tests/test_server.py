"""Unit, protocol, auth, and integration tests for the Week 3 GitHub Explorer MCP Server."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from ..server.auth import BearerAuthMiddleware
from ..server.config import ServerConfig
from ..server.github_client import (
    GitHubClient,
    GitHubNotFoundError,
    GitHubRateLimitError,
    GitHubTimeoutError,
)
from ..server.main import create_http_app, create_mcp_server


def _mock_transport(handler):
    return httpx.MockTransport(handler)


def _run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# GitHubClient unit tests (resilience, validation, rate limits, errors)
# ---------------------------------------------------------------------------


def test_search_repositories_and_rate_limit_warning():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/search/repositories"
        assert "language:python" in request.url.params["q"]
        return httpx.Response(
            200,
            headers={
                "X-RateLimit-Limit": "60",
                "X-RateLimit-Remaining": "5",
                "X-RateLimit-Reset": "1767225600",
            },
            json={
                "total_count": 1,
                "items": [
                    {
                        "full_name": "modelcontextprotocol/python-sdk",
                        "description": "Official Python SDK for MCP",
                        "stargazers_count": 15000,
                        "forks_count": 1200,
                        "language": "Python",
                        "open_issues_count": 42,
                        "html_url": "https://github.com/modelcontextprotocol/python-sdk",
                    }
                ],
            },
        )

    client = GitHubClient(
        config=ServerConfig(max_retries=0, rate_limit_warning_threshold=10),
        transport=_mock_transport(handler),
    )
    res = _run(client.search_repositories("mcp", language="python", limit=5))
    assert res["returned_count"] == 1
    assert res["repositories"][0]["full_name"] == "modelcontextprotocol/python-sdk"
    assert "rate_limit_warning" in res


def test_list_issues_filters_out_pull_requests():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/repos/octocat/hello-world/issues"
        return httpx.Response(
            200,
            json=[
                {
                    "number": 1,
                    "title": "Real bug",
                    "state": "open",
                    "user": {"login": "alice"},
                    "labels": [{"name": "bug"}],
                    "comments": 2,
                    "created_at": "2025-01-01T00:00:00Z",
                    "html_url": "https://github.com/octocat/hello-world/issues/1",
                },
                {
                    "number": 2,
                    "title": "A pull request",
                    "state": "open",
                    "user": {"login": "bob"},
                    "labels": [],
                    "comments": 0,
                    "pull_request": {"url": "https://api.github.com/repos/octocat/hello-world/pulls/2"},
                },
            ],
        )

    client = GitHubClient(config=ServerConfig(max_retries=0), transport=_mock_transport(handler))
    res = _run(client.list_repository_issues("octocat", "hello-world"))
    assert res["count"] == 1
    assert res["issues"][0]["number"] == 1


def test_get_issue_details_returns_body_and_comments():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/comments"):
            return httpx.Response(
                200,
                json=[
                    {
                        "user": {"login": "maintainer"},
                        "created_at": "2025-02-01T10:00:00Z",
                        "body": "Thanks for reporting!",
                    }
                ],
            )
        return httpx.Response(
            200,
            json={
                "number": 7,
                "title": "Crash on empty input",
                "state": "open",
                "user": {"login": "reporter"},
                "labels": [{"name": "bug"}],
                "body": "Steps to reproduce...",
                "created_at": "2025-02-01T09:00:00Z",
                "updated_at": "2025-02-01T10:00:00Z",
                "comments": 1,
                "html_url": "https://github.com/octocat/hello-world/issues/7",
            },
        )

    client = GitHubClient(config=ServerConfig(max_retries=0), transport=_mock_transport(handler))
    res = _run(client.get_issue_details("octocat", "hello-world", 7))
    assert res["number"] == 7
    assert res["comments_count"] == 1
    assert res["recent_comments"][0]["author"] == "maintainer"


def test_client_error_handling_404_429_timeout_and_validation():
    # 404 Not Found
    client_404 = GitHubClient(
        config=ServerConfig(max_retries=0),
        transport=_mock_transport(lambda _req: httpx.Response(404)),
    )
    with pytest.raises(GitHubNotFoundError):
        _run(client_404.get_repository_info("octocat", "does-not-exist"))

    # 429 Rate Limit
    client_429 = GitHubClient(
        config=ServerConfig(max_retries=0),
        transport=_mock_transport(
            lambda _req: httpx.Response(429, headers={"X-RateLimit-Remaining": "0"})
        ),
    )
    with pytest.raises(GitHubRateLimitError):
        _run(client_429.get_repository_info("octocat", "hello-world"))

    # Timeout
    def raise_timeout(_req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    client_timeout = GitHubClient(
        config=ServerConfig(max_retries=0),
        transport=_mock_transport(raise_timeout),
    )
    with pytest.raises(GitHubTimeoutError):
        _run(client_timeout.get_repository_info("octocat", "hello-world"))

    # Input validation
    with pytest.raises(ValueError, match="Invalid owner"):
        _run(client_404.get_repository_info("bad/owner", "repo"))
    with pytest.raises(ValueError, match="positive integer"):
        _run(client_404.get_issue_details("octocat", "hello-world", 0))


# ---------------------------------------------------------------------------
# FastMCP server registration tests (tools, resources, prompts)
# ---------------------------------------------------------------------------


def test_mcp_server_registers_tools_resources_and_prompts():
    client = GitHubClient(
        config=ServerConfig(max_retries=0),
        transport=_mock_transport(lambda _req: httpx.Response(200, json={"total_count": 0, "items": []})),
    )
    mcp = create_mcp_server(client=client)

    tools = _run(mcp.list_tools())
    tool_names = {t.name for t in tools}
    assert tool_names == {
        "search_repositories",
        "get_repository_info",
        "list_repository_issues",
        "get_issue_details",
    }

    resources = _run(mcp.list_resources())
    assert any(str(r.uri) == "github://rate-limit" for r in resources)

    prompts = _run(mcp.list_prompts())
    assert {p.name for p in prompts} == {"triage_issue", "repo_health_review"}

    # Empty search returns structured JSON with helpful message
    tool_result = _run(mcp.call_tool("search_repositories", {"query": "zzz-nonexistent"}))
    content_blocks = tool_result[0] if isinstance(tool_result, tuple) else tool_result
    raw_text = content_blocks[0].text
    payload = json.loads(raw_text)
    assert payload["returned_count"] == 0
    assert "No repositories matched" in payload["message"]


# ---------------------------------------------------------------------------
# HTTP Bearer Authentication Middleware tests (Extra Credit)
# ---------------------------------------------------------------------------


def test_bearer_auth_middleware_enforces_token_audience_and_strips_header():
    seen_headers: dict[str, str] = {}

    async def echo(request):
        seen_headers.clear()
        seen_headers.update(dict(request.headers))
        return JSONResponse({"ok": True})

    async def health(_request):
        return JSONResponse({"status": "ok"})

    inner = Starlette(routes=[Route("/mcp", echo), Route("/health", health)])
    wrapped = BearerAuthMiddleware(
        app=inner,
        expected_token="secret-mcp-token",
        expected_audience="https://mcp.example.com",
    )

    test_client = TestClient(wrapped)

    # /health is public
    assert test_client.get("/health").status_code == 200

    # Missing auth -> 401 with WWW-Authenticate
    r_missing = test_client.get("/mcp")
    assert r_missing.status_code == 401
    assert "Bearer" in r_missing.headers.get("www-authenticate", "")

    # Wrong token -> 401
    r_wrong = test_client.get("/mcp", headers={"Authorization": "Bearer wrong"})
    assert r_wrong.status_code == 401

    # Valid token, missing/wrong audience -> 401
    r_bad_aud = test_client.get(
        "/mcp",
        headers={"Authorization": "Bearer secret-mcp-token", "X-MCP-Audience": "https://other.example.com"},
    )
    assert r_bad_aud.status_code == 401

    # Valid token + valid audience -> 200 AND Authorization header stripped before reaching app
    r_ok = test_client.get(
        "/mcp",
        headers={
            "Authorization": "Bearer secret-mcp-token",
            "X-MCP-Audience": "https://mcp.example.com",
        },
    )
    assert r_ok.status_code == 200
    assert "authorization" not in {k.lower() for k in seen_headers}


def test_http_app_health_and_auth_integration():
    cfg = ServerConfig(mcp_api_key="test-key-123")
    http_app = create_http_app(config=cfg)
    test_client = TestClient(http_app)

    health = test_client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "server": "github-explorer", "auth_enabled": True}

    # Unauthenticated request to /mcp is rejected with 401
    unauth = test_client.post("/mcp", json={})
    assert unauth.status_code == 401


# ---------------------------------------------------------------------------
# Live GitHub REST API integration test
# ---------------------------------------------------------------------------


def test_live_github_get_repository_info():
    """Verify real GitHub REST API connectivity against the course repository."""
    client = GitHubClient(config=ServerConfig.from_env())
    info = _run(client.get_repository_info("mihail911", "modern-software-dev-assignments"))
    assert info["full_name"] == "mihail911/modern-software-dev-assignments"
    assert info["url"] == "https://github.com/mihail911/modern-software-dev-assignments"
