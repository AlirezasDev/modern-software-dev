from backend.app.services.extract import extract_action_items, extract_structured_items


def test_extract_action_items():
    text = """
    This is a note
    - TODO: write tests
    - ACTION: review PR
    - [ ] Update OpenAPI docs
    - NEXT: deploy staging
    - Ship it!
    Not actionable
    """.strip()
    items = extract_action_items(text)
    assert "TODO: write tests" in items
    assert "ACTION: review PR" in items
    assert "Update OpenAPI docs" in items
    assert "NEXT: deploy staging" in items
    assert "Ship it!" in items


def test_extract_structured_items_parses_metadata():
    text = """
    - [ ] P1 Fix SQLite lock @alice due:2025-11-15 #backend #bug
    - FIXME: p0 rotate keys @bob #security #security
    """.strip()
    tasks = extract_structured_items(text)
    assert len(tasks) == 2

    assert tasks[0].priority == "P1"
    assert tasks[0].owner == "alice"
    assert tasks[0].due_date == "2025-11-15"
    assert tasks[0].tags == ["backend", "bug"]

    assert tasks[1].priority == "P0"
    assert tasks[1].owner == "bob"
    assert tasks[1].due_date is None
    assert tasks[1].tags == ["security"]


def test_note_extract_endpoint_preview_and_apply(client):
    note = client.post(
        "/notes/",
        json={
            "title": "Launch Checklist",
            "content": "- [ ] P1 Run smoke tests @alireza due:2025-12-01 #qa\n- Ship it!",
        },
    ).json()

    preview = client.post(f"/notes/{note['id']}/extract").json()
    assert preview["applied"] is False
    assert len(preview["tasks"]) == 2
    assert preview["tasks"][0]["priority"] == "P1"
    assert preview["created_items"] == []

    applied = client.post(f"/notes/{note['id']}/extract", params={"apply": True}).json()
    assert applied["applied"] is True
    assert len(applied["created_items"]) == 2
