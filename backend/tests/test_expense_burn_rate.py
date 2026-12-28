from tests.conftest import auth_headers, register_and_login


def test_expense_burn_rate_projection(client):
    token, _ = register_and_login(client, email="burn@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Groceries",
            "amount": 500,
            "transaction_date": "2026-01-10",
            "payment_method": "Card",
            "description": "Jan Food",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Groceries",
            "amount": 700,
            "transaction_date": "2026-02-15",
            "payment_method": "Card",
            "description": "Feb Food",
        },
    )

    res = client.get("/api/expenses/burn-rate?month=2&year=2026", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["spent_so_far"] == 700.0
    assert data["previous_month_total"] == 500.0
    assert data["projected_month_end"] == 700.0
    assert data["daily_burn_rate"] == 25.0
    assert data["projected_vs_prev_pct"] == 40.0
