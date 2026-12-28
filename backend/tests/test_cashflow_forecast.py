from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_cashflow_runway_forecast_endpoint(client):
    token, _ = register_and_login(client, email="cashflow@spendwise.test")
    headers = auth_headers(token)

    today = date.today().isoformat()
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 3000,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
            "description": "Monthly Pay",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Rent",
            "amount": 1200,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
            "description": "Monthly Rent",
        },
    )

    res = client.get("/api/predictions/cashflow-forecast?days=90", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["current_balance"] == 1800.0
    assert data["status"] == "surplus"
    assert len(data["projection"]) == 7  # 0, 15, 30, 45, 60, 75, 90

    bad = client.get("/api/predictions/cashflow-forecast?days=10", headers=headers)
    assert bad.status_code == 400
