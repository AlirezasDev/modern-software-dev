def test_create_list_and_case_insensitive_search_notes(client):
    payload = {"title": "Architecture Review", "content": "Hello World #backend"}
    r = client.post("/notes/", json=payload)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["title"] == "Architecture Review"

    r = client.get("/notes/")
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # Empty search returns all notes
    r = client.get("/notes/search/")
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # Case-insensitive match on content and title
    r = client.get("/notes/search/", params={"q": "hello world"})
    assert r.status_code == 200
    assert any(item["id"] == data["id"] for item in r.json())

    r = client.get("/notes/search/", params={"q": "ARCHITECTURE"})
    assert r.status_code == 200
    assert any(item["id"] == data["id"] for item in r.json())


def test_update_and_delete_note(client):
    created = client.post("/notes/", json={"title": "Draft", "content": "Initial"}).json()
    note_id = created["id"]

    updated = client.put(
        f"/notes/{note_id}",
        json={"title": "Final", "content": "Updated body"},
    )
    assert updated.status_code == 200
    assert updated.json() == {"id": note_id, "title": "Final", "content": "Updated body"}

    # Empty update body -> 400
    empty_update = client.put(f"/notes/{note_id}", json={})
    assert empty_update.status_code == 400

    # Delete note -> 204, then GET -> 404
    deleted = client.delete(f"/notes/{note_id}")
    assert deleted.status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.delete(f"/notes/{note_id}").status_code == 404


def test_note_validation_errors(client):
    assert client.post("/notes/", json={"title": "   ", "content": "ok"}).status_code == 422
    assert client.post("/notes/", json={"title": "ok", "content": ""}).status_code == 422
    assert client.put("/notes/99999", json={"title": "Missing"}).status_code == 404


def test_extract_from_note_creates_action_items_and_returns_tags(client):
    note = client.post(
        "/notes/",
        json={
            "title": "Sprint Sync",
            "content": "Discuss release #Backend #release\n- TODO: add tests\n- Deploy now!",
        },
    ).json()

    res = client.post(f"/notes/{note['id']}/extract")
    assert res.status_code == 200
    body = res.json()
    assert body["note_id"] == note["id"]
    assert body["tags"] == ["backend", "release"]
    descriptions = [item["description"] for item in body["created_items"]]
    assert "TODO: add tests" in descriptions
    assert "Deploy now!" in descriptions

    # Persisted action items are visible via GET /action-items/
    all_actions = client.get("/action-items/").json()
    assert len(all_actions) == 2

    # Missing note -> 404
    assert client.post("/notes/99999/extract").status_code == 404
