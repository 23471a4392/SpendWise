from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_upcoming_recurring_obligations_expansion(client):
    token, _ = register_and_login(client, email="uprec@spendwise.test")
    headers = auth_headers(token)

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    res = client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Weekly Groceries Box",
            "payment_type": "Subscription",
            "category": "Groceries",
            "amount": 50,
            "frequency": "weekly",
            "next_due_date": tomorrow,
        },
    )
    assert res.status_code == 201

    up = client.get("/api/recurring/upcoming?days=30", headers=headers)
    assert up.status_code == 200
    data = up.get_json()
    assert data["occurrence_count"] >= 4
    assert data["total_obligation"] == data["occurrence_count"] * 50.0

    bad = client.get("/api/recurring/upcoming?days=0", headers=headers)
    assert bad.status_code == 400
