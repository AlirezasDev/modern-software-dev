def test_project_crud_and_relationships(client):
    proj = client.post(
        "/projects/",
        json={"name": "CS146S", "description": "Modern Software Developer"},
    )
    assert proj.status_code == 201
    p_id = proj.json()["id"]

    # Duplicate project name -> 409
    assert client.post("/projects/", json={"name": "CS146S"}).status_code == 409

    # Attach note and action item to project
    note = client.post(
        "/notes/",
        json={"title": "Week 7", "content": "Review PRs", "project_id": p_id},
    ).json()
    item = client.post(
        "/action-items/",
        json={"description": "Run tests", "project_id": p_id},
    ).json()

    assert note["project_id"] == p_id
    assert item["project_id"] == p_id

    # Invalid project_id -> 404
    assert (
        client.post(
            "/notes/",
            json={"title": "Bad", "content": "x", "project_id": 99999},
        ).status_code
        == 404
    )

    # Query project children and filter collection endpoints by project_id
    assert len(client.get(f"/projects/{p_id}/notes").json()) == 1
    assert len(client.get(f"/projects/{p_id}/action-items").json()) == 1
    assert len(client.get("/notes/", params={"project_id": p_id}).json()) == 1
    assert len(client.get("/action-items/", params={"project_id": p_id}).json()) == 1

    # Deleting project sets project_id to None without deleting notes/items
    assert client.delete(f"/projects/{p_id}").status_code == 204
    assert client.get(f"/notes/{note['id']}").json()["project_id"] is None
    assert client.get(f"/action-items/{item['id']}").json()["project_id"] is None
