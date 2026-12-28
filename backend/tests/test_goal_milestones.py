from tests.conftest import auth_headers, register_and_login


def test_goal_milestone_badges_api(client):
    token, _ = register_and_login(client, email="gmile@spendwise.test")
    headers = auth_headers(token)

    client.post("/api/goals", headers=headers, json={"title": "Emergency", "target_amount": 1000, "current_amount": 600})
    res = client.get("/api/goals/milestones", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_unlocked_badges"] == 2
    row = data["goals"][0]
    assert row["unlocked_milestones"] == [25, 50]
    assert row["next_milestone"] == 75
    assert row["amount_to_next"] == 150.0
