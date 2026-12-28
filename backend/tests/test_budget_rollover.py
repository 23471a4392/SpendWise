from tests.conftest import auth_headers, register_and_login


def test_budget_copy_month_with_rollover_and_pace(client):
    token, _ = register_and_login(client, email="budget_rollover@spendwise.test")
    headers = auth_headers(token)

    # Create Jan 2026 budget ($400) and spend $150 -> $250 unused
    b1 = client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Groceries", "month": 1, "year": 2026, "limit_amount": 400},
    )
    assert b1.status_code == 201

    tx = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Groceries",
            "amount": 150,
            "transaction_date": "2026-01-12",
            "payment_method": "Card",
            "description": "Jan Market",
        },
    )
    assert tx.status_code == 201

    # Copy Jan -> Feb with rollover_unused=True -> 400 + 250 = 650
    copy_res = client.post(
        "/api/budgets/copy-month",
        headers=headers,
        json={"source_month": 1, "source_year": 2026, "target_month": 2, "target_year": 2026, "rollover_unused": True},
    )
    assert copy_res.status_code == 201
    assert copy_res.get_json()["created_count"] == 1

    feb = client.get("/api/budgets?month=2&year=2026", headers=headers)
    assert feb.status_code == 200
    assert feb.get_json()["budgets"][0]["limit_amount"] == 650.0

    pace = client.get("/api/budgets/pace?month=2&year=2026", headers=headers)
    assert pace.status_code == 200
    assert pace.get_json()["total_remaining"] == 650.0
