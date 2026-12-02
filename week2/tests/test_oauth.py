"""Unit tests for OAuth 2.0 PKCE, caching, silent refresh, and mid-session expiry."""

from __future__ import annotations

import asyncio
import time
from unittest.mock import patch

import httpx
import pytest

from week2.oauth import (
    OAuthConfig,
    OAuthReauthRequiredError,
    OAuthToken,
    OAuthTokenManager,
    generate_pkce_pair,
)


def _run(coro):
    return asyncio.run(coro)


def test_pkce_and_authorize_url(tmp_path):
    verifier, challenge = generate_pkce_pair()
    assert len(verifier) >= 43
    assert verifier != challenge
    assert "=" not in challenge

    mgr = OAuthTokenManager(
        config=OAuthConfig(
            client_id="cid-123",
            client_secret="csec-456",
            token_file=tmp_path / "tokens.json",
        )
    )
    url = mgr.build_authorize_url(state="st-abc", code_challenge=challenge)
    assert "client_id=cid-123" in url
    assert "scope=public_repo" in url
    assert "code_challenge_method=S256" in url
    assert "state=st-abc" in url


def test_code_exchange_caches_and_silently_refreshes_expired_token(tmp_path):
    calls: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = dict(httpx.QueryParams(request.content.decode("utf-8")))
        calls.append(body)
        if body.get("grant_type") == "refresh_token":
            return httpx.Response(
                200,
                json={
                    "access_token": "ghu_refreshed_token",
                    "refresh_token": "ghr_new_refresh",
                    "expires_in": 3600,
                    "scope": "public_repo",
                },
            )
        return httpx.Response(
            200,
            json={
                "access_token": "ghu_initial_token",
                "refresh_token": "ghr_initial_refresh",
                "expires_in": 3600,
                "scope": "public_repo",
            },
        )

    token_file = tmp_path / "tokens.json"
    cfg = OAuthConfig(client_id="cid", client_secret="csec", token_file=token_file)
    mgr = OAuthTokenManager(config=cfg, transport=httpx.MockTransport(handler))

    # 1. Exchange code -> cached on disk
    tok = _run(mgr.exchange_code(code="auth-code-1", code_verifier="verif-1"))
    assert tok.access_token == "ghu_initial_token"
    assert token_file.exists()

    # 2. Simulate token expiry -> silent refresh happens without browser
    expired = OAuthToken(
        access_token="ghu_initial_token",
        refresh_token="ghr_initial_refresh",
        expires_at=time.time() - 10,
    )
    mgr.save_token(expired)

    with patch("webbrowser.open") as mock_browser:
        fresh = _run(mgr.get_valid_access_token(require_auth=True))
        mock_browser.assert_not_called()

    assert fresh == "ghu_refreshed_token"
    assert calls[-1]["grant_type"] == "refresh_token"


def test_revoked_refresh_token_raises_without_opening_browser(tmp_path):
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "bad_refresh_token"})

    token_file = tmp_path / "tokens.json"
    cfg = OAuthConfig(client_id="cid", client_secret="csec", token_file=token_file)
    mgr = OAuthTokenManager(config=cfg, transport=httpx.MockTransport(handler))
    mgr.save_token(
        OAuthToken(
            access_token="ghu_dead",
            refresh_token="ghr_revoked",
            expires_at=time.time() - 30,
        )
    )

    with patch("webbrowser.open") as mock_browser:
        with pytest.raises(OAuthReauthRequiredError, match="python -m week2.oauth login"):
            _run(mgr.get_valid_access_token(require_auth=True))
        mock_browser.assert_not_called()

    assert not token_file.exists()
