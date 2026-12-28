from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_dashboard_live_net_worth_snapshot(client):
    token, _ = register_and_login(client, email="nwsnap@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    client.post("/api/transactions", headers=headers, json={"type": "income", "category": "Salary", "amount": 5000, "transaction_date": today, "payment_method": "Bank Transfer"})
    client.post("/api/goals", headers=headers, json={"title": "Reserve", "target_amount": 3000, "current_amount": 1000})
    client.post("/api/investments", headers=headers, json={"symbol": "VTI", "name": "ETF", "asset_type": "ETF", "quantity": 10, "avg_cost_price": 200, "current_price": 250})
    client.post("/api/debts", headers=headers, json={"name": "Loan", "principal_amount": 1500, "interest_rate": 5.0, "tenure_months": 12})

    res = client.get("/api/dashboard/net-worth", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["cash_balance"] == 5000.0
    assert data["savings_total"] == 1000.0
    assert data["investments_total"] == 2500.0
    assert data["total_liabilities"] == 1500.0
    assert data["net_worth"] == 7000.0
