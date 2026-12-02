"""Bearer token / API key authentication middleware for HTTP MCP transport.

Aligned with the MCP Authorization specification:
- Validates ``Authorization: Bearer <token>`` using constant-time comparison.
- Optionally validates token audience (``X-MCP-Audience``) when configured.
- Returns HTTP 401 with ``WWW-Authenticate: Bearer`` on failure.
- Never forwards client MCP credentials to upstream external APIs.
"""

from __future__ import annotations

import hmac
import json
from typing import Any

from starlette.types import ASGIApp, Receive, Scope, Send


class BearerAuthMiddleware:
    """ASGI middleware enforcing Bearer token authentication on HTTP MCP routes."""

    def __init__(
        self,
        app: ASGIApp,
        expected_token: str | None,
        expected_audience: str | None = None,
        public_paths: tuple[str, ...] = ("/health",),
    ) -> None:
        self.app = app
        self.expected_token = expected_token
        self.expected_audience = expected_audience
        self.public_paths = public_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path in self.public_paths or not self.expected_token:
            await self.app(scope, receive, send)
            return

        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        auth_header = headers.get(b"authorization", b"").decode("latin-1").strip()

        if not auth_header.startswith("Bearer "):
            await self._send_unauthorized(send, "Missing or malformed Bearer token.")
            return

        presented_token = auth_header[len("Bearer ") :].strip()
        if not hmac.compare_digest(presented_token, self.expected_token):
            await self._send_unauthorized(send, "Invalid Bearer token.")
            return

        if self.expected_audience:
            audience = headers.get(b"x-mcp-audience", b"").decode("latin-1").strip()
            if not audience or not hmac.compare_digest(audience, self.expected_audience):
                await self._send_unauthorized(
                    send,
                    "Invalid or missing token audience.",
                    error_code="invalid_audience",
                )
                return

        # Strip client Authorization header so downstream handlers cannot forward it upstream
        sanitized_headers = [
            (k, v) for k, v in scope.get("headers", []) if k.lower() != b"authorization"
        ]
        sanitized_scope: dict[str, Any] = dict(scope)
        sanitized_scope["headers"] = sanitized_headers

        await self.app(sanitized_scope, receive, send)

    @staticmethod
    async def _send_unauthorized(
        send: Send,
        message: str,
        error_code: str = "invalid_token",
    ) -> None:
        body = json.dumps({"error": error_code, "error_description": message}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": 401,
                "headers": [
                    (b"content-type", b"application/json"),
                    (
                        b"www-authenticate",
                        f'Bearer realm="github-explorer-mcp", error="{error_code}"'.encode("latin-1"),
                    ),
                    (b"content-length", str(len(body)).encode("latin-1")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
