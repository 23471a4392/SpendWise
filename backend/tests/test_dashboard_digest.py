from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_dashboard_executive_quick_digest(client):
    token, _ = register_and_login(client, email="digestdash@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "income", "category": "Salary", "amount": 5000, "transaction_date": today, "payment_method": "Bank Transfer"},
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "expense", "category": "Rent", "amount": 1500, "transaction_date": today, "payment_method": "Bank Transfer"},
    )
    client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Overdue Water",
            "payment_type": "Custom",
            "category": "Utilities",
            "amount": 40,
            "frequency": "monthly",
            "next_due_date": (date.today() - timedelta(days=2)).isoformat(),
        },
    )
    client.post("/api/goals", headers=headers, json={"title": "Car Fund", "target_amount": 8000})

    res = client.get("/api/dashboard/digest", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["month_income"] == 5000.0
    assert data["month_expense"] == 1500.0
    assert data["month_net_cashflow"] == 3500.0
    assert data["savings_rate_pct"] == 70.0
    assert data["overdue_recurring_count"] == 1
    assert data["active_goals_count"] == 1
