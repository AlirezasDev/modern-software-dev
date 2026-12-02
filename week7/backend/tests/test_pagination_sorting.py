def test_notes_pagination_boundaries_and_sorting(client):
    titles = ["Charlie", "Alpha", "Echo", "Bravo", "Delta"]
    for t in titles:
        assert (
            client.post("/notes/", json={"title": t, "content": f"Body for {t}"}).status_code == 201
        )

    # Ascending title sort with pagination (page size 2)
    p1 = client.get("/notes/", params={"sort": "title", "skip": 0, "limit": 2}).json()
    p2 = client.get("/notes/", params={"sort": "title", "skip": 2, "limit": 2}).json()
    p3 = client.get("/notes/", params={"sort": "title", "skip": 4, "limit": 2}).json()
    p4 = client.get("/notes/", params={"sort": "title", "skip": 6, "limit": 2}).json()

    assert [n["title"] for n in p1] == ["Alpha", "Bravo"]
    assert [n["title"] for n in p2] == ["Charlie", "Delta"]
    assert [n["title"] for n in p3] == ["Echo"]
    assert p4 == []

    # Descending title sort
    desc_titles = [n["title"] for n in client.get("/notes/", params={"sort": "-title"}).json()]
    assert desc_titles == ["Echo", "Delta", "Charlie", "Bravo", "Alpha"]

    # Invalid sort field falls back safely without 500 error
    fallback = client.get("/notes/", params={"sort": "nonexistent_column"})
    assert fallback.status_code == 200
    assert len(fallback.json()) == 5

    # Invalid pagination parameters -> 422
    assert client.get("/notes/", params={"skip": -1}).status_code == 422
    assert client.get("/notes/", params={"limit": 0}).status_code == 422
    assert client.get("/notes/", params={"limit": 201}).status_code == 422


def test_action_items_pagination_sorting_and_filtering(client):
    descs = ["Zeta task", "Alpha task", "Mid task", "Beta task"]
    created = [client.post("/action-items/", json={"description": d}).json() for d in descs]
    # Mark Alpha and Beta as completed
    client.put(f"/action-items/{created[1]['id']}/complete")
    client.put(f"/action-items/{created[3]['id']}/complete")

    # Sort all items ascending by description with skip/limit
    page1 = client.get(
        "/action-items/", params={"sort": "description", "skip": 0, "limit": 2}
    ).json()
    page2 = client.get(
        "/action-items/", params={"sort": "description", "skip": 2, "limit": 2}
    ).json()
    assert [i["description"] for i in page1] == ["Alpha task", "Beta task"]
    assert [i["description"] for i in page2] == ["Mid task", "Zeta task"]

    # Combine completed filter + descending description sort + limit
    open_desc = client.get(
        "/action-items/",
        params={"completed": False, "sort": "-description", "limit": 1},
    ).json()
    assert len(open_desc) == 1
    assert open_desc[0]["description"] == "Zeta task"

    # Invalid pagination bounds -> 422
    assert client.get("/action-items/", params={"skip": -5}).status_code == 422
    assert client.get("/action-items/", params={"limit": 0}).status_code == 422
    assert client.get("/action-items/", params={"limit": 500}).status_code == 422
