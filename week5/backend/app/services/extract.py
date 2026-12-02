import re

TAG_PATTERN = re.compile(r"(?<!\w)#([A-Za-z][A-Za-z0-9_-]*)")
CHECKBOX_PATTERN = re.compile(r"^\s*[-*]\s*\[\s*\]\s+(.+)$")


def extract_action_items(text: str) -> list[str]:
    """Extract actionable items from checklist (- [ ]), TODO:, or exclamation (!) lines."""
    items: list[str] = []
    seen: set[str] = set()
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        checkbox_match = CHECKBOX_PATTERN.match(stripped)
        if checkbox_match:
            candidate = checkbox_match.group(1).strip()
        else:
            cleaned = stripped.lstrip("-* ").strip()
            if cleaned.endswith("!") or cleaned.lower().startswith("todo:"):
                candidate = cleaned
            else:
                continue
        if candidate and candidate.lower() not in seen:
            seen.add(candidate.lower())
            items.append(candidate)
    return items


def extract_tags(text: str) -> list[str]:
    """Extract unique lowercase #hashtags preserving first-seen order."""
    seen: set[str] = set()
    tags: list[str] = []
    for match in TAG_PATTERN.findall(text):
        normalized = match.lower()
        if normalized not in seen:
            seen.add(normalized)
            tags.append(normalized)
    return tags


def extract_note_metadata(text: str) -> dict[str, list[str]]:
    """Extract both action items and #hashtags from note content."""
    return {
        "action_items": extract_action_items(text),
        "tags": extract_tags(text),
    }
