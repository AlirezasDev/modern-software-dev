"""Protocol-level MCP tests exercising week2.server over real MCP JSON-RPC sessions."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import anyio
import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.memory import create_connected_server_and_client_session

from week2.github_api import GitHubOAuthClient
from week2.oauth import OAuthConfig, OAuthToken, OAuthTokenManager
from week2.server import create_server


def test_mcp_protocol_tool_composition_brake_and_errors(tmp_path):
    """Exercise full MCP JSON-RPC protocol: list_tools, schema checks, chaining, dry_run brake, and errors."""
    posted_comments: list[dict] = []
    fail_with_401 = {"active": False}

    def github_handler(request: httpx.Request) -> httpx.Response:
        if fail_with_401["active"]:
            return httpx.Response(401, json={"message": "Bad credentials"})

        path = request.url.path
        if path == "/search/repositories":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "full_name": "mihail911/modern-software-dev-assignments",
                            "description": "Stanford CS146S assignments",
                            "stargazers_count": 500,
                            "open_issues_count": 3,
                            "html_url": "https://github.com/mihail911/modern-software-dev-assignments",
                            "node_id": "DROPPED_NOISE",
                        }
                    ]
                },
            )
        if path == "/repos/mihail911/modern-software-dev-assignments/issues":
            return httpx.Response(
                200,
                json=[
                    {
                        "number": 12,
                        "title": "Clarify Week 2 OAuth scope",
                        "state": "open",
                        "user": {"login": "student1"},
                        "labels": [{"name": "question"}],
                        "comments": 1,
                    }
                ],
            )
        if path == "/repos/mihail911/modern-software-dev-assignments/issues/12":
            return httpx.Response(
                200,
                json={
                    "number": 12,
                    "title": "Clarify Week 2 OAuth scope",
                    "state": "open",
                    "user": {"login": "student1"},
                    "labels": [{"name": "question"}],
                    "body": "Which minimal scope should we request?",
                    "html_url": "https://github.com/mihail911/modern-software-dev-assignments/issues/12",
                },
            )
        if path == "/repos/mihail911/modern-software-dev-assignments/issues/12/comments":
            if request.method == "POST":
                body = json.loads(request.content.decode("utf-8"))
                posted_comments.append(body)
                return httpx.Response(
                    201,
                    json={
                        "id": 9001,
                        "html_url": "https://github.com/mihail911/modern-software-dev-assignments/issues/12#issuecomment-9001",
                    },
                )
            return httpx.Response(
                200,
                json=[{"user": {"login": "ta"}, "body": "Use public_repo for public issue comments."}],
            )
        if path == "/repos/mihail911/modern-software-dev-assignments/issues/9999":
            return httpx.Response(404, json={"message": "Not Found"})
        return httpx.Response(404, json={"message": "Not Found"})

    tok_mgr = OAuthTokenManager(
        config=OAuthConfig(client_id="cid", client_secret="csec", token_file=tmp_path / "tok.json")
    )
    tok_mgr.save_token(OAuthToken(access_token="ghu_live_valid", expires_at=time.time() + 3600))
    gh_client = GitHubOAuthClient(token_manager=tok_mgr, transport=httpx.MockTransport(github_handler))
    mcp_server = create_server(client=gh_client)

    async def scenario():
        async with create_connected_server_and_client_session(mcp_server._mcp_server) as session:
            # 1. Verify advertised tools, schema enums, and readOnlyHint annotations
            listed = await session.list_tools()
            by_name = {t.name: t for t in listed.tools}
            assert set(by_name) == {
                "search_repositories",
                "list_issues",
                "get_issue",
                "create_issue_comment",
            }
            assert by_name["search_repositories"].annotations.readOnlyHint is True
            assert by_name["create_issue_comment"].annotations.readOnlyHint is False
            sort_schema = by_name["search_repositories"].inputSchema["properties"]["sort"]
            assert set(sort_schema["enum"]) == {"stars", "forks", "updated"}

            # 2. Chain search_repositories -> list_issues -> get_issue
            r_search = await session.call_tool("search_repositories", {"query": "modern-software-dev"})
            search_data = json.loads(r_search.content[0].text)
            assert search_data["ok"] is True
            assert "node_id" not in search_data["repositories"][0]
            owner = search_data["repositories"][0]["owner"]
            repo = search_data["repositories"][0]["repo"]

            r_list = await session.call_tool("list_issues", {"owner": owner, "repo": repo})
            list_data = json.loads(r_list.content[0].text)
            issue_num = list_data["issues"][0]["issue_number"]
            assert issue_num == 12

            r_get = await session.call_tool("get_issue", {"owner": owner, "repo": repo, "issue_number": issue_num})
            get_data = json.loads(r_get.content[0].text)
            assert get_data["ok"] is True
            assert len(get_data["recent_comments"]) == 1

            # 3. Write tool brake: default dry_run=True previews without posting
            r_prev = await session.call_tool(
                "create_issue_comment",
                {"owner": owner, "repo": repo, "issue_number": issue_num, "body": "Confirmed: `public_repo` works!"},
            )
            prev_data = json.loads(r_prev.content[0].text)
            assert prev_data["dry_run"] is True
            assert len(posted_comments) == 0

            # Commit with dry_run=False
            r_post = await session.call_tool(
                "create_issue_comment",
                {
                    "owner": owner,
                    "repo": repo,
                    "issue_number": issue_num,
                    "body": "Confirmed: `public_repo` works!",
                    "dry_run": False,
                },
            )
            post_data = json.loads(r_post.content[0].text)
            assert post_data["dry_run"] is False
            assert post_data["comment_id"] == 9001
            assert len(posted_comments) == 1

            # 4. Non-retryable 404 error
            r_404 = await session.call_tool("get_issue", {"owner": owner, "repo": repo, "issue_number": 9999})
            err_404 = json.loads(r_404.content[0].text)
            assert err_404["ok"] is False
            assert err_404["error_code"] == "not_found"
            assert err_404["retryable"] is False

            # 5. Mid-session token death (401) -> structured non-retryable auth_expired
            fail_with_401["active"] = True
            r_401 = await session.call_tool(
                "create_issue_comment",
                {"owner": owner, "repo": repo, "issue_number": issue_num, "body": "Test", "dry_run": False},
            )
            err_401 = json.loads(r_401.content[0].text)
            assert err_401["ok"] is False
            assert err_401["error_code"] == "auth_expired"
            assert err_401["retryable"] is False
            assert "python -m week2.oauth login" in err_401["action"]

    anyio.run(scenario)


def test_mcp_stdio_subprocess_live_handshake_and_tool_chain():
    """Spawn `python -m week2.server` as a real STDIO subprocess and chain live GitHub tools."""
    repo_root = str(Path(__file__).resolve().parents[2])

    async def scenario():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "week2.server"],
            cwd=repo_root,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert len(tools.tools) == 4

                # Live chained call: search_repositories -> list_issues
                r1 = await session.call_tool(
                    "search_repositories",
                    {"query": "fastapi", "language": "python", "limit": 1},
                )
                d1 = json.loads(r1.content[0].text)
                assert d1["ok"] is True
                assert d1["count"] >= 1
                top = d1["repositories"][0]

                r2 = await session.call_tool(
                    "list_issues",
                    {"owner": top["owner"], "repo": top["repo"], "state": "all", "limit": 3},
                )
                d2 = json.loads(r2.content[0].text)
                assert d2["ok"] is True
                assert d2["owner"] == top["owner"]

    anyio.run(scenario)
