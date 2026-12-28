from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_dashboard_savings_rate_trend(client):
    token, _ = register_and_login(client, email="savtrend@spendwise.test")
    headers = auth_headers(token)

    today = date.today().isoformat()
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 4000,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
            "description": "Salary",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Housing",
            "amount": 1000,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
            "description": "Rent",
        },
    )

    res = client.get("/api/dashboard/savings-trend?months=6", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["series"]) == 6
    current = data["series"][-1]
    assert current["savings_rate_pct"] == 75.0
    assert current["expense_ratio_pct"] == 25.0
    assert data["average_savings_rate_pct"] == 75.0

    bad = client.get("/api/dashboard/savings-trend?months=0", headers=headers)
    assert bad.status_code == 400
