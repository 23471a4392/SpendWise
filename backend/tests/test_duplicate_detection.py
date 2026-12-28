from tests.conftest import auth_headers, register_and_login


def test_duplicate_transaction_detection_api(client):
    token, _ = register_and_login(client, email="duptx@spendwise.test")
    headers = auth_headers(token)

    for dt, desc in [("2026-04-10", "Coffee Shop A"), ("2026-04-11", "Coffee Shop A"), ("2026-04-25", "Coffee Shop later")]:
        res = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Dining",
                "amount": 12.50,
                "transaction_date": dt,
                "payment_method": "Card",
                "description": desc,
            },
        )
        assert res.status_code == 201

    dup = client.get("/api/transactions/duplicates?window_days=3", headers=headers)
    assert dup.status_code == 200
    data = dup.get_json()
    assert data["duplicate_pair_count"] == 1
    assert data["pairs"][0]["days_apart"] == 1
    assert data["pairs"][0]["amount"] == 12.50

    bad = client.get("/api/transactions/duplicates?window_days=99", headers=headers)
    assert bad.status_code == 400
