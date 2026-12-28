from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_goal_monthly_savings_velocity_api(client):
    token, _ = register_and_login(client, email="vel@spendwise.test")
    headers = auth_headers(token)

    g_res = client.post(
        "/api/goals",
        headers=headers,
        json={"title": "House Deposit", "target_amount": 50000, "current_amount": 600},
    )
    assert g_res.status_code == 201
    goal_id = g_res.get_json()["goal"]["id"]

    c_res = client.post(
        f"/api/goals/{goal_id}/contribute",
        headers=headers,
        json={"amount": 600, "contribution_date": date.today().isoformat(), "note": "Monthly save"},
    )
    assert c_res.status_code == 201

    vel = client.get("/api/goals/velocity?months=6", headers=headers)
    assert vel.status_code == 200
    data = vel.get_json()
    assert data["total_contributed"] == 1200.0
    assert data["average_monthly_velocity"] == 200.0
    assert len(data["series"]) == 6

    bad = client.get("/api/goals/velocity?months=0", headers=headers)
    assert bad.status_code == 400
