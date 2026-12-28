from tests.conftest import auth_headers, register_and_login


def test_weekday_spending_patterns_api(client):
    token, _ = register_and_login(client, email="wkday@spendwise.test")
    headers = auth_headers(token)

    # 2026-04-17 is Friday, 2026-04-18 is Saturday
    for dt, amt in [("2026-04-17", 40), ("2026-04-18", 120), ("2026-04-18", 30)]:
        client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Dining",
                "amount": amt,
                "transaction_date": dt,
                "payment_method": "Card",
                "description": "Meal",
            },
        )

    res = client.get(
        "/api/analytics/weekday-patterns?start_date=2026-04-01&end_date=2026-04-30",
        headers=headers,
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["peak_day"] == "Saturday"
    assert len(data["days"]) == 7
    sat = next(d for d in data["days"] if d["name"] == "Saturday")
    assert sat["total_spent"] == 150.0
    assert sat["transaction_count"] == 2
