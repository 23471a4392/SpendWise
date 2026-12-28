from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_overdue_recurring_payments_api(client):
    token, _ = register_and_login(client, email="rov@spendwise.test")
    headers = auth_headers(token)

    past = (date.today() - timedelta(days=5)).isoformat()
    future = (date.today() + timedelta(days=10)).isoformat()
    client.post("/api/recurring", headers=headers, json={"title": "Past Bill", "payment_type": "Custom", "category": "Utilities", "amount": 75, "frequency": "monthly", "next_due_date": past})
    client.post("/api/recurring", headers=headers, json={"title": "Future Bill", "payment_type": "Custom", "category": "Utilities", "amount": 40, "frequency": "monthly", "next_due_date": future})

    res = client.get("/api/recurring/overdue", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["overdue_count"] == 1
    assert data["total_overdue_amount"] == 75.0
    assert data["items"][0]["days_overdue"] == 5
