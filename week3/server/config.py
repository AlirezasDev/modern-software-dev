"""Runtime configuration for the Week 3 GitHub Explorer MCP Server."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class ServerConfig:
    """Configuration loaded from environment variables."""

    github_api_base_url: str = "https://api.github.com"
    github_token: str | None = None
    http_timeout_seconds: float = 15.0
    max_retries: int = 2
    rate_limit_warning_threshold: int = 10
    mcp_api_key: str | None = None
    mcp_expected_audience: str | None = None
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> ServerConfig:
        return cls(
            github_api_base_url=os.getenv("GITHUB_API_BASE_URL", "https://api.github.com").rstrip("/"),
            github_token=os.getenv("GITHUB_TOKEN") or None,
            http_timeout_seconds=float(os.getenv("HTTP_TIMEOUT_SECONDS", "15.0")),
            max_retries=int(os.getenv("MAX_RETRIES", "2")),
            rate_limit_warning_threshold=int(os.getenv("RATE_LIMIT_WARNING_THRESHOLD", "10")),
            mcp_api_key=os.getenv("MCP_API_KEY") or None,
            mcp_expected_audience=os.getenv("MCP_EXPECTED_AUDIENCE") or None,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )
