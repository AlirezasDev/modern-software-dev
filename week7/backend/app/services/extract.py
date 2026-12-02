import re
from dataclasses import dataclass, field

CHECKBOX_RE = re.compile(r"^\s*[-*•]\s*\[\s*\]\s+(.+)$")
PREFIX_RE = re.compile(r"^(?:todo|action|next|fixme)\s*:\s*", re.IGNORECASE)
TAG_RE = re.compile(r"(?<!\w)#([A-Za-z][A-Za-z0-9_-]*)")
OWNER_RE = re.compile(r"(?<!\w)@([A-Za-z][A-Za-z0-9_.-]*)")
DUE_RE = re.compile(r"\bdue:(\d{4}-\d{2}-\d{2})\b", re.IGNORECASE)
PRIORITY_RE = re.compile(r"\b(P[0-3])\b", re.IGNORECASE)


@dataclass(frozen=True)
class ExtractedTask:
    text: str
    priority: str | None = None
    owner: str | None = None
    due_date: str | None = None
    tags: list[str] = field(default_factory=list)


def _is_action_candidate(raw_line: str) -> str | None:
    stripped = raw_line.strip()
    if not stripped:
        return None
    cb = CHECKBOX_RE.match(stripped)
    if cb:
        return cb.group(1).strip()
    cleaned = stripped.lstrip("-*• ").strip()
    if PREFIX_RE.match(cleaned) or cleaned.endswith("!"):
        return cleaned
    return None


def extract_structured_items(text: str) -> list[ExtractedTask]:
    """Parse actionable lines along with optional priority (P0-P3), @owner, due:YYYY-MM-DD, and #tags."""
    tasks: list[ExtractedTask] = []
    seen: set[str] = set()
    for raw_line in text.splitlines():
        candidate = _is_action_candidate(raw_line)
        if not candidate:
            continue
        key = candidate.lower()
        if key in seen:
            continue
        seen.add(key)

        priority_match = PRIORITY_RE.search(candidate)
        owner_match = OWNER_RE.search(candidate)
        due_match = DUE_RE.search(candidate)
        tags = list(dict.fromkeys(t.lower() for t in TAG_RE.findall(candidate)))

        tasks.append(
            ExtractedTask(
                text=candidate,
                priority=priority_match.group(1).upper() if priority_match else None,
                owner=owner_match.group(1) if owner_match else None,
                due_date=due_match.group(1) if due_match else None,
                tags=tags,
            )
        )
    return tasks


def extract_action_items(text: str) -> list[str]:
    """Return deduplicated action-item strings extracted from free-form notes."""
    return [task.text for task in extract_structured_items(text)]
