from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_budget_alerts_tiered_summary(client):
    token, _ = register_and_login(client, email="balerts@spendwise.test")
    headers = auth_headers(token)
    today = date.today()

    for cat, limit, spent in [("Dining", 100, 80), ("Travel", 100, 95), ("Shopping", 100, 120), ("Health", 100, 30)]:
        client.post(
            "/api/budgets",
            headers=headers,
            json={"category": cat, "month": today.month, "year": today.year, "limit_amount": limit},
        )
        client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": cat,
                "amount": spent,
                "transaction_date": today.isoformat(),
                "payment_method": "Card",
                "description": f"{cat} spend",
            },
        )

    res = client.get(f"/api/budgets/alerts?month={today.month}&year={today.year}", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_alerts"] == 3
    assert [x["category"] for x in data["warning_75"]] == ["Dining"]
    assert [x["category"] for x in data["critical_90"]] == ["Travel"]
    assert [x["category"] for x in data["exceeded_100"]] == ["Shopping"]
    assert data["exceeded_100"][0]["overage_amount"] == 20.0
