from backend.app.services.extract import (
    extract_action_items,
    extract_note_metadata,
    extract_tags,
)


def test_extract_action_items():
    text = """
    This is a note
    - TODO: write tests
    - Ship it!
    Not actionable
    """.strip()
    items = extract_action_items(text)
    assert "TODO: write tests" in items
    assert "Ship it!" in items


def test_extract_tags_deduplicates_and_normalizes():
    text = "Working on #FastAPI migration with #sqlite_db and #fastapi #release-v1."
    tags = extract_tags(text)
    assert tags == ["fastapi", "sqlite_db", "release-v1"]


def test_extract_note_metadata_combines_items_and_tags():
    text = "Planning #sprint-4 #API\n- TODO: sync docs\n- Run pytest!"
    meta = extract_note_metadata(text)
    assert meta["tags"] == ["sprint-4", "api"]
    assert meta["action_items"] == ["TODO: sync docs", "Run pytest!"]
