def test_create_complete_list_patch_and_delete_action_item(client):
    payload = {"description": "Ship it"}
    r = client.post("/action-items/", json=payload)
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["completed"] is False
    assert "created_at" in item and "updated_at" in item

    # Get single item
    fetched = client.get(f"/action-items/{item['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["description"] == "Ship it"

    r = client.put(f"/action-items/{item['id']}/complete")
    assert r.status_code == 200
    assert r.json()["completed"] is True

    r = client.get("/action-items/", params={"completed": True, "limit": 5, "sort": "-created_at"})
    assert r.status_code == 200
    assert len(r.json()) >= 1

    r = client.patch(f"/action-items/{item['id']}", json={"description": "Updated"})
    assert r.status_code == 200
    assert r.json()["description"] == "Updated"

    # Validation & empty patch errors
    assert client.post("/action-items/", json={"description": "   "}).status_code == 422
    assert client.patch(f"/action-items/{item['id']}", json={}).status_code == 400

    # Delete and verify 404
    assert client.delete(f"/action-items/{item['id']}").status_code == 204
    assert client.get(f"/action-items/{item['id']}").status_code == 404
    assert client.delete(f"/action-items/{item['id']}").status_code == 404
