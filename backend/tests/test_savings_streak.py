from tests.conftest import auth_headers, register_and_login


def test_positive_cashflow_savings_streak(client):
    token, _ = register_and_login(client, email="streak@spendwise.test")
    headers = auth_headers(token)

    entries = [
        ("income", 1000, "2026-01-10"),
        ("expense", 500, "2026-01-15"),  # +500
        ("income", 1000, "2026-02-10"),
        ("expense", 600, "2026-02-15"),  # +400 (streak 2)
        ("income", 400, "2026-03-10"),
        ("expense", 900, "2026-03-15"),  # -500 (reset)
        ("income", 1200, "2026-04-10"),
        ("expense", 700, "2026-04-15"),  # +500 (current streak 1)
    ]
    for ttype, amt, dt in entries:
        client.post(
            "/api/transactions",
            headers=headers,
            json={"type": ttype, "category": "General", "amount": amt, "transaction_date": dt, "payment_method": "Card"},
        )

    res = client.get("/api/analytics/savings-streak", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["months_tracked"] == 4
    assert data["positive_months"] == 3
    assert data["longest_streak"] == 2
    assert data["current_streak"] == 1
