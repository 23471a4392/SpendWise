from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_top_overspend_budget_categories(client):
    token, _ = register_and_login(client, email="oversp@spendwise.test")
    headers = auth_headers(token)
    today = date.today()

    client.post("/api/budgets", headers=headers, json={"category": "Dining", "month": today.month, "year": today.year, "limit_amount": 100})
    client.post("/api/budgets", headers=headers, json={"category": "Travel", "month": today.month, "year": today.year, "limit_amount": 200})
    client.post("/api/transactions", headers=headers, json={"type": "expense", "category": "Dining", "amount": 180, "transaction_date": today.isoformat(), "payment_method": "Card"})
    client.post("/api/transactions", headers=headers, json={"type": "expense", "category": "Travel", "amount": 350, "transaction_date": today.isoformat(), "payment_method": "Card"})

    res = client.get(f"/api/budgets/overspend?month={today.month}&year={today.year}", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["overspent_count"] == 2
    assert data["total_overage"] == 230.0
    assert data["categories"][0]["category"] == "Travel"
