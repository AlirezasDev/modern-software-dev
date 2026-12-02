def test_notes_search_pagination_and_sorting(client):
    client.post("/notes/", json={"title": "Zebra Plan", "content": "Hello world"})
    client.post("/notes/", json={"title": "Alpha Spec", "content": "hello architecture"})
    client.post("/notes/", json={"title": "Middle Note", "content": "Unrelated body"})

    # Case-insensitive search with pagination and title_asc sort
    r = client.get(
        "/notes/search/",
        params={"q": "HELLO", "page": 1, "page_size": 1, "sort": "title_asc"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["title"] == "Alpha Spec"

    # Second page returns Zebra Plan
    r2 = client.get(
        "/notes/search/",
        params={"q": "HELLO", "page": 2, "page_size": 1, "sort": "title_asc"},
    )
    assert r2.status_code == 200
    assert r2.json()["items"][0]["title"] == "Zebra Plan"

    # Page past end returns empty list with accurate total
    r3 = client.get("/notes/search/", params={"q": "HELLO", "page": 5, "page_size": 1})
    assert r3.status_code == 200
    assert r3.json()["items"] == []
    assert r3.json()["total"] == 2


def test_notes_full_crud_and_validation(client):
    created = client.post("/notes/", json={"title": "Draft", "content": "Initial"}).json()
    note_id = created["id"]

    updated = client.put(f"/notes/{note_id}", json={"title": "Final", "content": "Updated"})
    assert updated.status_code == 200
    assert updated.json()["title"] == "Final"
    assert updated.json()["content"] == "Updated"

    # Empty update body -> 400
    assert client.put(f"/notes/{note_id}", json={}).status_code == 400
    # Blank fields -> 422
    assert client.post("/notes/", json={"title": "   ", "content": "x"}).status_code == 422
    assert client.put(f"/notes/{note_id}", json={"title": "  "}).status_code == 422

    # Delete -> 204, subsequent GET/DELETE -> 404
    assert client.delete(f"/notes/{note_id}").status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.delete(f"/notes/{note_id}").status_code == 404


def test_note_extract_preview_and_apply(client):
    note = client.post(
        "/notes/",
        json={
            "title": "Release Prep",
            "content": "Sync #Backend #Release\n- [ ] Run migrations\n- TODO: tag v1.0",
        },
    ).json()

    # Preview mode (apply=false) does not persist items or tags
    preview = client.post(f"/notes/{note['id']}/extract", params={"apply": False})
    assert preview.status_code == 200
    p_data = preview.json()
    assert p_data["applied"] is False
    assert p_data["extracted_tags"] == ["backend", "release"]
    assert "Run migrations" in p_data["extracted_items"]
    assert p_data["created_items"] == []
    assert client.get("/action-items/").json() == []

    # Apply mode (apply=true) persists action items and attaches tags
    applied = client.post(f"/notes/{note['id']}/extract", params={"apply": True})
    assert applied.status_code == 200
    a_data = applied.json()
    assert a_data["applied"] is True
    assert len(a_data["created_items"]) == 2
    assert {t["name"] for t in a_data["attached_tags"]} == {"backend", "release"}

    # Note now appears when filtered by tag
    tagged_notes = client.get("/notes/", params={"tag": "backend"}).json()
    assert len(tagged_notes) == 1
    assert tagged_notes[0]["id"] == note["id"]
