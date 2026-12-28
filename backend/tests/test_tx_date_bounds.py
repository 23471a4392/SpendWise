from tests.conftest import auth_headers, register_and_login


def test_transaction_date_bounds_api(client):
    token, _ = register_and_login(client, email="tbounds@spendwise.test")
    headers = auth_headers(token)

    for dt in ("2026-01-10", "2026-03-11"):
        client.post(
            "/api/transactions",
            headers=headers,
            json={"type": "expense", "category": "General", "amount": 25, "transaction_date": dt, "payment_method": "Card"},
        )

    res = client.get("/api/transactions/date-bounds", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["earliest_date"] == "2026-01-10"
    assert data["latest_date"] == "2026-03-11"
    assert data["span_days"] == 60
    assert data["transaction_count"] == 2
