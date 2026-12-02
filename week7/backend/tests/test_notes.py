def test_create_list_patch_and_delete_notes(client):
    payload = {"title": "Test", "content": "Hello world"}
    r = client.post("/notes/", json=payload)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["title"] == "Test"
    assert "created_at" in data and "updated_at" in data

    r = client.get("/notes/")
    assert r.status_code == 200
    assert len(r.json()) >= 1

    r = client.get("/notes/", params={"q": "hello", "limit": 10, "sort": "-created_at"})
    assert r.status_code == 200
    assert len(r.json()) >= 1

    note_id = data["id"]
    r = client.patch(f"/notes/{note_id}", json={"title": "Updated"})
    assert r.status_code == 200
    assert r.json()["title"] == "Updated"

    # Validation & empty patch errors
    assert client.post("/notes/", json={"title": "   ", "content": "ok"}).status_code == 422
    assert client.patch(f"/notes/{note_id}", json={}).status_code == 400

    # Delete and verify 404
    assert client.delete(f"/notes/{note_id}").status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.delete(f"/notes/{note_id}").status_code == 404
