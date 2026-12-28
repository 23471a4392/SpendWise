from tests.conftest import auth_headers, register_and_login


def test_monthly_transaction_rollup_summary(client):
    token, _ = register_and_login(client, email="mrollup@spendwise.test")
    headers = auth_headers(token)

    for ttype, cat, amt, dt in [
        ("income", "Salary", 3000, "2026-01-05"),
        ("expense", "Rent", 1000, "2026-01-06"),
        ("expense", "Dining", 200, "2026-03-14"),
    ]:
        client.post(
            "/api/transactions",
            headers=headers,
            json={"type": ttype, "category": cat, "amount": amt, "transaction_date": dt, "payment_method": "Card"},
        )

    res = client.get("/api/transactions/monthly-summary?year=2026", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["months"]) == 12
    assert data["annual_income"] == 3000.0
    assert data["annual_expense"] == 1200.0
    assert data["annual_net"] == 1800.0
    assert data["months"][0]["net"] == 2000.0
    assert data["months"][2]["expense"] == 200.0
