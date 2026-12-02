def test_action_items_filter_and_bulk_complete(client):
    a1 = client.post("/action-items/", json={"description": "Task 1"}).json()
    a2 = client.post("/action-items/", json={"description": "Task 2"}).json()
    a3 = client.post("/action-items/", json={"description": "Task 3"}).json()

    # Complete single item
    done = client.put(f"/action-items/{a1['id']}/complete")
    assert done.status_code == 200
    assert done.json()["completed"] is True

    # Filter completed=true vs completed=false
    assert len(client.get("/action-items/", params={"completed": True}).json()) == 1
    assert len(client.get("/action-items/", params={"completed": False}).json()) == 2

    # Bulk complete with nonexistent ID must fail (404) and roll back atomically
    bad_bulk = client.post("/action-items/bulk-complete", json={"ids": [a2["id"], 99999]})
    assert bad_bulk.status_code == 404
    open_items = client.get("/action-items/", params={"completed": False}).json()
    assert {item["id"] for item in open_items} == {a2["id"], a3["id"]}

    # Valid bulk complete updates both in one transaction
    good_bulk = client.post("/action-items/bulk-complete", json={"ids": [a2["id"], a3["id"]]})
    assert good_bulk.status_code == 200
    assert good_bulk.json()["updated_count"] == 2
    assert client.get("/action-items/", params={"completed": False}).json() == []
    assert len(client.get("/action-items/", params={"completed": True}).json()) == 3


def test_action_item_validation_and_not_found(client):
    assert client.post("/action-items/", json={"description": "   "}).status_code == 422
    assert client.put("/action-items/99999/complete").status_code == 404
    assert client.post("/action-items/bulk-complete", json={"ids": []}).status_code == 422
