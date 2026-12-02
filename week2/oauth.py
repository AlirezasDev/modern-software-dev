"""OAuth 2.0 Authorization Code + PKCE token manager for the GitHub MCP Server.

Supports:
- Full authorization-code + PKCE (S256) interactive login (`python -m week2.oauth login`).
- Local JSON token cache stored outside the git repository.
- Silent token refresh on expiry without opening a browser.
- Non-interactive mid-session failure (raises `OAuthReauthRequiredError`) so a
  long-running MCP server never attempts to launch a browser during a tool call.
"""

from __future__ import annotations

import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import time
import urllib.parse
import webbrowser
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_TOKEN_FILE = Path.home() / ".config" / "cs146s-week2-mcp" / "github_tokens.json"
GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
DEFAULT_SCOPES = ("public_repo",)


class OAuthReauthRequiredError(RuntimeError):
    """Raised when no valid token exists and silent refresh fails (user must re-login)."""


@dataclass
class OAuthToken:
    access_token: str
    token_type: str = "bearer"
    scope: str = "public_repo"
    refresh_token: str | None = None
    expires_at: float | None = None  # Unix timestamp; None means non-expiring token

    def is_expired(self, skew_seconds: int = 60) -> bool:
        if self.expires_at is None:
            return False
        return time.time() >= (self.expires_at - skew_seconds)


@dataclass(frozen=True)
class OAuthConfig:
    client_id: str
    client_secret: str
    redirect_uri: str = "http://127.0.0.1:8765/callback"
    scopes: tuple[str, ...] = DEFAULT_SCOPES
    token_file: Path = DEFAULT_TOKEN_FILE
    authorize_url: str = GITHUB_AUTHORIZE_URL
    token_url: str = GITHUB_TOKEN_URL

    @classmethod
    def from_env(cls) -> OAuthConfig:
        token_override = os.getenv("GITHUB_OAUTH_TOKEN_FILE")
        return cls(
            client_id=os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip(),
            client_secret=os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "").strip(),
            redirect_uri=os.getenv("GITHUB_OAUTH_REDIRECT_URI", "http://127.0.0.1:8765/callback").strip(),
            token_file=Path(token_override) if token_override else DEFAULT_TOKEN_FILE,
        )


def generate_pkce_pair() -> tuple[str, str]:
    """Return a (code_verifier, S256 code_challenge) pair per RFC 7636."""
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


class OAuthTokenManager:
    """Manages OAuth token acquisition, caching, and silent refresh."""

    def __init__(
        self,
        config: OAuthConfig | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config or OAuthConfig.from_env()
        self._transport = transport
        self._cached: OAuthToken | None = None

    def build_authorize_url(self, state: str, code_challenge: str) -> str:
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "scope": " ".join(self.config.scopes),
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        return f"{self.config.authorize_url}?{urllib.parse.urlencode(params)}"

    def load_cached_token(self) -> OAuthToken | None:
        if self._cached is not None:
            return self._cached
        if not self.config.token_file.exists():
            return None
        try:
            raw = json.loads(self.config.token_file.read_text(encoding="utf-8"))
            self._cached = OAuthToken(**raw)
            return self._cached
        except Exception:
            return None

    def save_token(self, token: OAuthToken) -> None:
        self._cached = token
        self.config.token_file.parent.mkdir(parents=True, exist_ok=True)
        self.config.token_file.write_text(json.dumps(asdict(token), indent=2), encoding="utf-8")

    def invalidate_token(self) -> None:
        """Clear cached access token when upstream rejects it (e.g. HTTP 401)."""
        self._cached = None
        if self.config.token_file.exists():
            self.config.token_file.unlink(missing_ok=True)

    async def exchange_code(self, code: str, code_verifier: str) -> OAuthToken:
        """Exchange an authorization code + PKCE verifier for an OAuth token."""
        payload = {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "code": code,
            "redirect_uri": self.config.redirect_uri,
            "code_verifier": code_verifier,
        }
        async with httpx.AsyncClient(
            timeout=15.0,
            headers={"Accept": "application/json"},
            transport=self._transport,
        ) as client:
            resp = await client.post(self.config.token_url, data=payload)
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()

        if "error" in data or "access_token" not in data:
            raise OAuthReauthRequiredError(
                f"OAuth code exchange failed: {data.get('error_description') or data.get('error') or 'missing access_token'}"
            )

        expires_in = data.get("expires_in")
        token = OAuthToken(
            access_token=data["access_token"],
            token_type=data.get("token_type", "bearer"),
            scope=data.get("scope", " ".join(self.config.scopes)),
            refresh_token=data.get("refresh_token"),
            expires_at=(time.time() + float(expires_in)) if expires_in else None,
        )
        self.save_token(token)
        return token

    async def refresh_access_token(self, refresh_token: str) -> OAuthToken:
        """Silently refresh an expired access token without user interaction."""
        if not self.config.client_id or not self.config.client_secret:
            raise OAuthReauthRequiredError(
                "GITHUB_OAUTH_CLIENT_ID and GITHUB_OAUTH_CLIENT_SECRET are required to refresh tokens."
            )
        payload = {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        async with httpx.AsyncClient(
            timeout=15.0,
            headers={"Accept": "application/json"},
            transport=self._transport,
        ) as client:
            resp = await client.post(self.config.token_url, data=payload)
            if resp.status_code >= 400:
                self.invalidate_token()
                raise OAuthReauthRequiredError(
                    f"OAuth token refresh failed (HTTP {resp.status_code}). "
                    "Run `python -m week2.oauth login` to re-authenticate."
                )
            data: dict[str, Any] = resp.json()

        if "error" in data or "access_token" not in data:
            self.invalidate_token()
            raise OAuthReauthRequiredError(
                f"OAuth refresh rejected ({data.get('error', 'unknown')}). "
                "Run `python -m week2.oauth login` to re-authenticate."
            )

        expires_in = data.get("expires_in")
        token = OAuthToken(
            access_token=data["access_token"],
            token_type=data.get("token_type", "bearer"),
            scope=data.get("scope", " ".join(self.config.scopes)),
            refresh_token=data.get("refresh_token") or refresh_token,
            expires_at=(time.time() + float(expires_in)) if expires_in else None,
        )
        self.save_token(token)
        return token

    async def get_valid_access_token(self, *, require_auth: bool = False) -> str | None:
        """Return a valid cached access token, silently refreshing if expired.

        NEVER opens a browser during a tool call. When `require_auth=True` and no
        valid token can be obtained, raises `OAuthReauthRequiredError`.
        """
        token = self.load_cached_token()
        if token is None:
            if require_auth:
                raise OAuthReauthRequiredError(
                    "No cached GitHub OAuth token found. "
                    "Ask the user to run `python -m week2.oauth login` in a terminal."
                )
            return None

        if not token.is_expired():
            return token.access_token

        if token.refresh_token:
            refreshed = await self.refresh_access_token(token.refresh_token)
            return refreshed.access_token

        self.invalidate_token()
        if require_auth:
            raise OAuthReauthRequiredError(
                "Cached GitHub OAuth token expired and no refresh_token is available. "
                "Ask the user to run `python -m week2.oauth login` in a terminal."
            )
        return None


def run_interactive_login() -> None:
    """CLI helper (`python -m week2.oauth login`) to complete Authorization Code + PKCE login."""
    import asyncio

    cfg = OAuthConfig.from_env()
    if not cfg.client_id or not cfg.client_secret:
        print(
            "Error: Set GITHUB_OAUTH_CLIENT_ID and GITHUB_OAUTH_CLIENT_SECRET in your environment.",
            file=sys.stderr,
        )
        sys.exit(1)

    manager = OAuthTokenManager(config=cfg)
    state = secrets.token_urlsafe(24)
    verifier, challenge = generate_pkce_pair()
    auth_url = manager.build_authorize_url(state=state, code_challenge=challenge)

    parsed_redirect = urllib.parse.urlparse(cfg.redirect_uri)
    host = parsed_redirect.hostname or "127.0.0.1"
    port = parsed_redirect.port or 8765
    captured: dict[str, str] = {}

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            captured["code"] = (qs.get("code") or [""])[0]
            captured["state"] = (qs.get("state") or [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h2>GitHub OAuth complete. You may close this tab.</h2>")

        def log_message(self, _format: str, *_args: Any) -> None:
            return

    server = http.server.HTTPServer((host, port), CallbackHandler)
    print(f"Opening browser for GitHub OAuth login...\n{auth_url}", file=sys.stderr)
    webbrowser.open(auth_url)
    server.handle_request()
    server.server_close()

    if captured.get("state") != state or not captured.get("code"):
        print("Error: OAuth state mismatch or missing authorization code.", file=sys.stderr)
        sys.exit(1)

    token = asyncio.run(manager.exchange_code(code=captured["code"], code_verifier=verifier))
    print(f"OAuth login succeeded. Cached token saved to {cfg.token_file} (scope={token.scope})", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "login":
        run_interactive_login()
    else:
        print("Usage: python -m week2.oauth login", file=sys.stderr)
