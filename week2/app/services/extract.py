"""Action item extraction service (heuristic and LLM-powered).

Exercise 1 adds ``extract_action_items_llm()`` using structured JSON outputs via
the Google Gemini API (default) or local Ollama (when ``LLM_PROVIDER=ollama``).
"""

from __future__ import annotations

import json
import os
import re

from dotenv import load_dotenv

from ..config import Settings
from ..schemas import ActionItemList

load_dotenv()

BULLET_PREFIX_PATTERN = re.compile(r"^\s*([-*•]|\d+\.)\s+")
KEYWORD_PREFIXES = (
    "todo:",
    "action:",
    "next:",
)

LLM_SYSTEM_PROMPT = """You are an expert assistant that extracts concrete, actionable tasks from free-form meeting notes, checklists, or prose.

Rules:
1. Extract only genuinely actionable tasks (ignore background narrative, greetings, or status statements with no required action).
2. Clean up leading bullet symbols (-, *, •, 1.), checkbox markers ([ ], [todo]), and prefixes (TODO:, Action:, Next:) so each item reads as a crisp action phrase.
3. Preserve the original intent without inventing tasks that are not in the text.
4. If the input contains no actionable tasks, return an empty list.
5. Return ONLY valid JSON matching the schema: {"items": ["task 1", "task 2"]}."""


def _is_action_line(line: str) -> bool:
    stripped = line.strip().lower()
    if not stripped:
        return False
    if BULLET_PREFIX_PATTERN.match(stripped):
        return True
    if any(stripped.startswith(prefix) for prefix in KEYWORD_PREFIXES):
        return True
    if "[ ]" in stripped or "[todo]" in stripped:
        return True
    return False


def _deduplicate_items(items: list[str]) -> list[str]:
    """Strip whitespace and deduplicate items case-insensitively while preserving order."""
    seen: set[str] = set()
    unique: list[str] = []
    for raw in items:
        cleaned = raw.strip()
        if not cleaned:
            continue
        lowered = cleaned.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        unique.append(cleaned)
    return unique


def extract_action_items(text: str) -> list[str]:
    """Extract action items using deterministic regex and imperative heuristics."""
    lines = text.splitlines()
    extracted: list[str] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if _is_action_line(line):
            cleaned = BULLET_PREFIX_PATTERN.sub("", line).strip()
            cleaned = cleaned.removeprefix("[ ]").strip()
            cleaned = cleaned.removeprefix("[todo]").strip()
            extracted.append(cleaned)

    # Fallback: if nothing matched, heuristically split into sentences and pick imperative-like ones
    if not extracted:
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        for sentence in sentences:
            s = sentence.strip()
            if not s:
                continue
            if _looks_imperative(s):
                extracted.append(s)

    return _deduplicate_items(extracted)


def _looks_imperative(sentence: str) -> bool:
    words = re.findall(r"[A-Za-z']+", sentence)
    if not words:
        return False
    first = words[0]
    imperative_starters = {
        "add",
        "create",
        "implement",
        "fix",
        "update",
        "write",
        "check",
        "verify",
        "refactor",
        "document",
        "design",
        "investigate",
    }
    return first.lower() in imperative_starters


# ---------------------------------------------------------------------------
# Exercise 1: LLM-powered structured action item extraction
# ---------------------------------------------------------------------------


def _call_gemini_structured(text: str, model: str) -> ActionItemList:
    """Invoke Google Gemini API with a Pydantic JSON response schema."""
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY (or GOOGLE_API_KEY) is not set. "
            "Add it to your .env file or switch LLM_PROVIDER=ollama."
        )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=f"Extract all action items from the following notes:\n\n{text}",
        config=types.GenerateContentConfig(
            system_instruction=LLM_SYSTEM_PROMPT,
            temperature=0.0,
            response_mime_type="application/json",
            response_schema=ActionItemList,
        ),
    )

    if getattr(response, "parsed", None) is not None:
        return ActionItemList.model_validate(response.parsed)

    raw_text = (response.text or "").strip()
    if not raw_text:
        return ActionItemList(items=[])
    return ActionItemList.model_validate_json(raw_text)


def _call_ollama_structured(text: str, model: str) -> ActionItemList:
    """Invoke local Ollama with structured JSON schema output."""
    from ollama import chat as ollama_chat

    response = ollama_chat(
        model=model,
        messages=[
            {"role": "system", "content": LLM_SYSTEM_PROMPT},
            {"role": "user", "content": f"Extract all action items from the following notes:\n\n{text}"},
        ],
        format=ActionItemList.model_json_schema(),
        options={"temperature": 0.0},
    )
    raw_content = response.message.content
    return ActionItemList.model_validate(json.loads(raw_content))


def extract_action_items_llm(text: str) -> list[str]:
    """Extract action items from free-form notes using an LLM with structured output.

    Uses Google Gemini (``LLM_PROVIDER=gemini``, default) or local Ollama
    (``LLM_PROVIDER=ollama``). Returns a deduplicated list of action item strings.
    """
    if not text or not text.strip():
        return []

    settings = Settings.from_env()
    if settings.llm_provider == "ollama":
        result = _call_ollama_structured(text=text, model=settings.ollama_model)
    else:
        result = _call_gemini_structured(text=text, model=settings.gemini_model)

    return _deduplicate_items(result.items)
