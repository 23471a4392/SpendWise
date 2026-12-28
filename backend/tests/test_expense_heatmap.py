from tests.conftest import auth_headers, register_and_login


def test_expense_daily_heatmap_api(client):
    token, _ = register_and_login(client, email="heatmap@spendwise.test")
    headers = auth_headers(token)

    for day, amt in [("2026-03-01", 20), ("2026-03-02", 60), ("2026-03-03", 100)]:
        res = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Dining",
                "amount": amt,
                "transaction_date": day,
                "payment_method": "Card",
                "description": f"Meal {day}",
            },
        )
        assert res.status_code == 201

    hm = client.get("/api/expenses/heatmap?year=2026", headers=headers)
    assert hm.status_code == 200
    data = hm.get_json()
    assert data["active_days"] == 3
    assert data["max_daily_spend"] == 100.0
    by_date = {d["date"]: d["intensity"] for d in data["days"]}
    assert by_date["2026-03-01"] == 1
    assert by_date["2026-03-02"] == 3
    assert by_date["2026-03-03"] == 4

    bad = client.get("/api/expenses/heatmap?year=1999", headers=headers)
    assert bad.status_code == 400
