from tests.conftest import auth_headers, register_and_login


def test_completed_goals_archive_api(client):
    token, _ = register_and_login(client, email="gcomp@spendwise.test")
    headers = auth_headers(token)

    client.post("/api/goals", headers=headers, json={"title": "Phone", "target_amount": 800, "current_amount": 800})
    client.post("/api/goals", headers=headers, json={"title": "House", "target_amount": 50000, "current_amount": 1000})

    res = client.get("/api/goals/completed", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["completed_count"] == 1
    assert data["total_achieved_amount"] == 800.0
    assert data["goals"][0]["title"] == "Phone"
