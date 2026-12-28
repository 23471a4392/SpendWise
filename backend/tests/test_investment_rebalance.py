from tests.conftest import auth_headers, register_and_login


def test_investment_portfolio_rebalance_plan(client):
    token, _ = register_and_login(client, email="rebal@spendwise.test")
    headers = auth_headers(token)

    r1 = client.post(
        "/api/investments",
        headers=headers,
        json={
            "symbol": "VTI",
            "name": "Total Stock Market ETF",
            "asset_type": "ETF",
            "quantity": 10,
            "avg_cost_price": 200,
            "current_price": 200,
        },
    )
    assert r1.status_code == 201
    r2 = client.post(
        "/api/investments",
        headers=headers,
        json={
            "symbol": "BND",
            "name": "Total Bond ETF",
            "asset_type": "Bond",
            "quantity": 5,
            "avg_cost_price": 100,
            "current_price": 100,
        },
    )
    assert r2.status_code == 201

    # Current: ETF=2000, Bond=500 -> Total=2500. Target 60/40 -> ETF=1500 (-500 sell), Bond=1000 (+500 buy)
    res = client.post(
        "/api/investments/rebalance",
        headers=headers,
        json={"targets": {"ETF": 60, "Bond": 40}},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["current_portfolio_value"] == 2500.0
    by_type = {p["asset_type"]: p for p in data["plan"]}
    assert by_type["ETF"]["action"] == "sell"
    assert by_type["ETF"]["delta_amount"] == -500.0
    assert by_type["Bond"]["action"] == "buy"
    assert by_type["Bond"]["delta_amount"] == 500.0

    bad = client.post("/api/investments/rebalance", headers=headers, json={"targets": {"ETF": 70}})
    assert bad.status_code == 400
