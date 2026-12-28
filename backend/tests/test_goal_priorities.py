from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_goal_priority_urgency_ranking(client):
    token, _ = register_and_login(client, email="gprio@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/goals",
        headers=headers,
        json={"title": "Far Goal", "target_amount": 5000, "deadline": (date.today() + timedelta(days=200)).isoformat()},
    )
    client.post(
        "/api/goals",
        headers=headers,
        json={"title": "Soon Goal", "target_amount": 1000, "current_amount": 200, "deadline": (date.today() + timedelta(days=15)).isoformat()},
    )

    res = client.get("/api/goals/priorities", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["active_count"] == 2
    assert data["goals"][0]["title"] == "Soon Goal"
    assert data["goals"][0]["urgency"] == "urgent"
    assert data["goals"][1]["urgency"] == "flexible"
