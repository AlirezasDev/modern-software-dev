import re

TAG_PATTERN = re.compile(r"(?<!\w)#([A-Za-z][A-Za-z0-9_-]*)")


def extract_action_items(text: str) -> list[str]:
    lines = [line.strip("- ") for line in text.splitlines() if line.strip()]
    return [line for line in lines if line.endswith("!") or line.lower().startswith("todo:")]


def extract_tags(text: str) -> list[str]:
    """Extract unique lowercase #tag identifiers from text while preserving order."""
    seen: set[str] = set()
    tags: list[str] = []
    for match in TAG_PATTERN.findall(text):
        normalized = match.lower()
        if normalized not in seen:
            seen.add(normalized)
            tags.append(normalized)
    return tags


def extract_note_metadata(text: str) -> dict[str, list[str]]:
    """Return both extracted action items and #tags for a note body."""
    return {
        "action_items": extract_action_items(text),
        "tags": extract_tags(text),
    }
