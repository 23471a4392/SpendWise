from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_goal_what_if_pace_simulator(client):
    token, _ = register_and_login(client, email="goal_sim@spendwise.test")
    headers = auth_headers(token)

    deadline = (date.today() + timedelta(days=180)).isoformat()
    create_res = client.post(
        "/api/goals",
        headers=headers,
        json={
            "title": "New Laptop",
            "category": "Tech",
            "target_amount": 1500,
            "current_amount": 300,
            "deadline": deadline,
        },
    )
    assert create_res.status_code == 201
    goal_id = create_res.get_json()["goal"]["id"]

    # $300/month -> 4 months to cover $1200 remaining -> beats 180-day deadline
    sim_fast = client.post(
        f"/api/goals/{goal_id}/simulate",
        headers=headers,
        json={"monthly_contribution": 300},
    )
    assert sim_fast.status_code == 200
    fast_data = sim_fast.get_json()
    assert fast_data["remaining_amount"] == 1200.0
    assert fast_data["months_to_complete"] == 4
    assert fast_data["on_track_for_deadline"] is True

    # $50/month -> 24 months -> misses 180-day deadline
    sim_slow = client.post(
        f"/api/goals/{goal_id}/simulate",
        headers=headers,
        json={"monthly_contribution": 50},
    )
    assert sim_slow.status_code == 200
    assert sim_slow.get_json()["on_track_for_deadline"] is False

    bad = client.post(f"/api/goals/{goal_id}/simulate", headers=headers, json={"monthly_contribution": -10})
    assert bad.status_code == 400
