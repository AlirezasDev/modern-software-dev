def test_tags_crud_and_note_attachment(client):
    # Create tag and verify duplicate returns 409
    t1 = client.post("/tags/", json={"name": "#Backend"})
    assert t1.status_code == 201
    tag = t1.json()
    assert tag["name"] == "backend"
    assert client.post("/tags/", json={"name": "backend"}).status_code == 409

    # Create note and attach tag by ID and by name
    note = client.post("/notes/", json={"title": "API", "content": "Design"}).json()
    attached = client.post(f"/notes/{note['id']}/tags", json={"tag_id": tag["id"]})
    assert attached.status_code == 200
    assert [t["name"] for t in attached.json()["tags"]] == ["backend"]

    attached2 = client.post(f"/notes/{note['id']}/tags", json={"name": "urgent"})
    assert attached2.status_code == 200
    assert {t["name"] for t in attached2.json()["tags"]} == {"backend", "urgent"}

    # List tags returns both sorted alphabetically
    all_tags = client.get("/tags/").json()
    assert [t["name"] for t in all_tags] == ["backend", "urgent"]

    # Detach tag from note
    detached = client.delete(f"/notes/{note['id']}/tags/{tag['id']}")
    assert detached.status_code == 200
    assert [t["name"] for t in detached.json()["tags"]] == ["urgent"]

    # Delete tag
    assert client.delete(f"/tags/{tag['id']}").status_code == 204
    assert client.delete(f"/tags/{tag['id']}").status_code == 404
