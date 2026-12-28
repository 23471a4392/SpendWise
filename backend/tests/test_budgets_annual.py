from tests.conftest import auth_headers, register_and_login


def test_annual_budget_performance_overview(client):
    token, _ = register_and_login(client, email="bannual@spendwise.test")
    headers = auth_headers(token)

    client.post("/api/budgets", headers=headers, json={"category": "Groceries", "month": 1, "year": 2026, "limit_amount": 400})
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "expense", "category": "Groceries", "amount": 200, "transaction_date": "2026-01-12", "payment_method": "Card"},
    )
    client.post("/api/budgets", headers=headers, json={"category": "Groceries", "month": 2, "year": 2026, "limit_amount": 600})

    res = client.get("/api/budgets/annual?year=2026", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["months"]) == 12
    assert data["annual_limit"] == 1000.0
    assert data["annual_spent"] == 200.0
    assert data["overall_utilization_pct"] == 20.0
    assert data["months"][0]["utilization_pct"] == 50.0
