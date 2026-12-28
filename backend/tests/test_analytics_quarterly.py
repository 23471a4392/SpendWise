from tests.conftest import auth_headers, register_and_login


def test_quarterly_financial_rollup_api(client):
    token, _ = register_and_login(client, email="qtr@spendwise.test")
    headers = auth_headers(token)

    for ttype, amt, dt in [
        ("income", 4000, "2026-02-01"),
        ("expense", 1000, "2026-03-01"),
        ("income", 5000, "2026-08-10"),
        ("expense", 2500, "2026-09-10"),
    ]:
        client.post(
            "/api/transactions",
            headers=headers,
            json={"type": ttype, "category": "General", "amount": amt, "transaction_date": dt, "payment_method": "Card"},
        )

    res = client.get("/api/analytics/quarterly?year=2026", headers=headers)
    assert res.status_code == 200
    qs = res.get_json()["quarters"]
    assert len(qs) == 4
    assert qs[0]["quarter"] == "Q1" and qs[0]["savings_rate_pct"] == 75.0
    assert qs[2]["quarter"] == "Q3" and qs[2]["savings_rate_pct"] == 50.0
