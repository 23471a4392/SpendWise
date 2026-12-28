from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_subscription_renewal_tracker_and_cost_projections(client):
    token_a, _ = register_and_login(client, email="sub_a@spendwise.test")
    token_b, _ = register_and_login(client, email="sub_b@spendwise.test")
    soon = (date.today() + timedelta(days=3)).isoformat()

    # Create monthly + yearly subscriptions
    s1 = client.post(
        "/api/subscriptions",
        headers=auth_headers(token_a),
        json={
            "service_name": "Cloud Workspace Pro",
            "category": "Education",
            "billing_cycle": "monthly",
            "amount": 20.0,
            "next_renewal_date": soon,
            "cancel_notice_days": 7,
        },
    )
    assert s1.status_code == 201
    assert s1.get_json()["subscription"]["cancel_window_alert"] is True

    s2 = client.post(
        "/api/subscriptions",
        headers=auth_headers(token_a),
        json={
            "service_name": "Annual Domain Suite",
            "category": "Utilities",
            "billing_cycle": "yearly",
            "amount": 120.0,
            "next_renewal_date": (date.today() + timedelta(days=60)).isoformat(),
        },
    )
    assert s2.status_code == 201

    ov = client.get("/api/subscriptions", headers=auth_headers(token_a)).get_json()
    assert ov["summary"]["active_count"] == 2
    assert ov["summary"]["monthly_total"] == 30.0
    assert ov["summary"]["annual_total"] == 360.0
    assert ov["summary"]["cancel_alert_count"] == 1

    # Record renewal -> creates expense transaction & advances next_renewal_date
    sub_id = s1.get_json()["subscription"]["id"]
    ren = client.post(f"/api/subscriptions/{sub_id}/renew", headers=auth_headers(token_a))
    assert ren.status_code == 200
    assert ren.get_json()["transaction"]["amount"] == 20.0
    assert ren.get_json()["subscription"]["next_renewal_date"] > soon

    # User B isolated
    ov_b = client.get("/api/subscriptions", headers=auth_headers(token_b)).get_json()
    assert ov_b["summary"]["active_count"] == 0
