from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_category_usage_stats_api(client):
    token, _ = register_and_login(client, email="catusage@spendwise.test")
    headers = auth_headers(token)
    today = date.today()

    for amt in (40, 60):
        client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Groceries",
                "amount": amt,
                "transaction_date": today.isoformat(),
                "payment_method": "Card",
                "description": "Market",
            },
        )
    client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Groceries", "month": today.month, "year": today.year, "limit_amount": 300},
    )

    res = client.get("/api/categories/usage", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["category_count"] == 1
    row = data["usage"][0]
    assert row["category"] == "Groceries"
    assert row["transaction_count"] == 2
    assert row["total_amount"] == 100.0
    assert row["budget_count"] == 1
