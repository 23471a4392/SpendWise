from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_recurring_payment_pause_and_resume_toggle(client):
    token, _ = register_and_login(client, email="rptog@spendwise.test")
    headers = auth_headers(token)

    r = client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Gym Membership",
            "payment_type": "Subscription",
            "category": "Health",
            "amount": 45,
            "frequency": "monthly",
            "next_due_date": date.today().isoformat(),
        },
    )
    assert r.status_code == 201
    rp_id = r.get_json()["item"]["id"]

    p = client.post(f"/api/recurring/{rp_id}/toggle", headers=headers)
    assert p.status_code == 200
    assert p.get_json()["status"] == "paused"
    assert p.get_json()["item"]["is_active"] is False

    resumed = client.post(f"/api/recurring/{rp_id}/toggle", headers=headers)
    assert resumed.status_code == 200
    assert resumed.get_json()["status"] == "active"
    assert resumed.get_json()["item"]["is_active"] is True
