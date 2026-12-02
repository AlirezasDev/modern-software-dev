from backend.app.services.extract import (
    extract_action_items,
    extract_note_metadata,
    extract_tags,
)


def test_extract_action_items_checkboxes_todos_and_exclamations():
    text = """
    This is a note
    - [ ] Set up SQLAlchemy indexes
    * [ ] Add bulk complete endpoint
    - TODO: write tests
    - Ship it!
    Not actionable
    """.strip()
    items = extract_action_items(text)
    assert items == [
        "Set up SQLAlchemy indexes",
        "Add bulk complete endpoint",
        "TODO: write tests",
        "Ship it!",
    ]


def test_extract_tags_and_note_metadata():
    text = "Planning #Sprint5 #backend #sprint5\n- [ ] Review PR"
    assert extract_tags(text) == ["sprint5", "backend"]
    meta = extract_note_metadata(text)
    assert meta == {"action_items": ["Review PR"], "tags": ["sprint5", "backend"]}
