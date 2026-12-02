"""Unified LLM chat adapter supporting Google Gemini API and local Ollama.

Provides an ``ollama.chat``-compatible interface (returning an object with
``response.message.content``) so all Week 1 prompting scripts work seamlessly
with either the Gemini API (default) or a local Ollama server.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv

load_dotenv()

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class ChatMessage:
    """Minimal chat message container matching ``ollama``'s response shape."""

    role: str
    content: str


@dataclass(frozen=True)
class ChatResponse:
    """Minimal chat response container matching ``ollama``'s response shape."""

    message: ChatMessage
    model: str


def _chat_with_gemini(
    messages: list[dict[str, str]],
    options: dict[str, Any] | None = None,
) -> ChatResponse:
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY (or GOOGLE_API_KEY) is not set. "
            "Add it to a local .env file (see .env.example) or export it in your shell."
        )

    gemini_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)

    system_parts: list[str] = []
    contents: list[types.Content] = []
    for msg in messages:
        role = msg.get("role", "user")
        text = msg.get("content", "")
        if role == "system":
            if text.strip():
                system_parts.append(text)
        elif role == "assistant":
            contents.append(types.Content(role="model", parts=[types.Part.from_text(text=text)]))
        else:
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=text)]))

    config_kwargs: dict[str, Any] = {}
    if system_parts:
        config_kwargs["system_instruction"] = "\n\n".join(system_parts)
    if options and "temperature" in options and options["temperature"] is not None:
        config_kwargs["temperature"] = float(options["temperature"])

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=gemini_model,
        contents=contents,
        config=types.GenerateContentConfig(**config_kwargs),
    )

    text = response.text or ""
    return ChatResponse(
        message=ChatMessage(role="assistant", content=text),
        model=gemini_model,
    )


def chat(
    model: str,
    messages: list[dict[str, str]],
    options: dict[str, Any] | None = None,
) -> Any:
    """Send a chat completion request using Gemini (default) or Ollama.

    Controlled via environment variables:
      - ``LLM_PROVIDER``: ``"gemini"`` (default) or ``"ollama"``.
      - ``GEMINI_API_KEY`` / ``GOOGLE_API_KEY``: API key for Gemini.
      - ``GEMINI_MODEL``: Gemini model name (default: ``gemini-2.5-flash``).
    """
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if provider == "ollama":
        from ollama import chat as ollama_chat

        return ollama_chat(model=model, messages=messages, options=options)

    return _chat_with_gemini(messages=messages, options=options)
