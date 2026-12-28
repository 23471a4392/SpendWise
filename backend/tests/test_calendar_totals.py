from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_calendar_month_totals_api(client):
    token, _ = register_and_login(client, email="caltot@spendwise.test")
    headers = auth_headers(token)
    today = date.today()

    client.post("/api/transactions", headers=headers, json={"type": "income", "category": "Salary", "amount": 3000, "transaction_date": today.isoformat(), "payment_method": "Bank Transfer"})
    client.post("/api/transactions", headers=headers, json={"type": "expense", "category": "Dining", "amount": 500, "transaction_date": today.isoformat(), "payment_method": "Card"})
    client.post("/api/recurring", headers=headers, json={"title": "Net", "payment_type": "Internet Bill", "category": "Utilities", "amount": 100, "frequency": "monthly", "next_due_date": today.isoformat()})

    res = client.get(f"/api/calendar/totals?month={today.month}&year={today.year}", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["income"] == 3000.0
    assert data["expense"] == 500.0
    assert data["recurring_due"] == 100.0
    assert data["projected_net"] == 2400.0
