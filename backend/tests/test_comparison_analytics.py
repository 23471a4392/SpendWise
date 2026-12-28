from tests.conftest import auth_headers, register_and_login


def test_financial_period_comparison_analytics(client):
    token, _ = register_and_login(client, email="compare_user@spendwise.test")
    headers = auth_headers(token)

    # Period B (Jan 2026)
    res1 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 4000,
            "transaction_date": "2026-01-10",
            "payment_method": "Bank Transfer",
            "description": "Jan Salary",
        },
    )
    assert res1.status_code == 201

    res2 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Groceries",
            "amount": 500,
            "transaction_date": "2026-01-15",
            "payment_method": "Card",
            "description": "Jan Groceries",
        },
    )
    assert res2.status_code == 201

    # Period A (Feb 2026)
    res3 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 4500,
            "transaction_date": "2026-02-10",
            "payment_method": "Bank Transfer",
            "description": "Feb Salary",
        },
    )
    assert res3.status_code == 201

    res4 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Groceries",
            "amount": 600,
            "transaction_date": "2026-02-15",
            "payment_method": "Card",
            "description": "Feb Groceries",
        },
    )
    assert res4.status_code == 201

    cmp_res = client.get(
        "/api/analytics/compare?period_a_start=2026-02-01&period_a_end=2026-02-28&period_b_start=2026-01-01&period_b_end=2026-01-31",
        headers=headers,
    )
    assert cmp_res.status_code == 200
    data = cmp_res.get_json()
    assert data["period_a"]["income"] == 4500.0
    assert data["period_b"]["income"] == 4000.0
    assert data["deltas"]["income_diff"] == 500.0
    assert data["deltas"]["expense_diff"] == 100.0
    assert len(data["category_breakdown"]) == 1
    assert data["category_breakdown"][0]["category"] == "Groceries"
    assert data["category_breakdown"][0]["change_pct"] == 20.0

    # Invalid range order
    bad_res = client.get(
        "/api/analytics/compare?period_a_start=2026-03-10&period_a_end=2026-03-01",
        headers=headers,
    )
    assert bad_res.status_code == 400
