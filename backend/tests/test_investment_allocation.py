from tests.conftest import auth_headers, register_and_login


def test_investment_allocation_detail_api(client):
    token, _ = register_and_login(client, email="allocdet@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/investments",
        headers=headers,
        json={"symbol": "VOO", "name": "S&P 500 ETF", "asset_type": "ETF", "quantity": 10, "avg_cost_price": 400, "current_price": 440},
    )
    client.post(
        "/api/investments",
        headers=headers,
        json={"symbol": "TLT", "name": "Treasury Bond ETF", "asset_type": "Bond", "quantity": 10, "avg_cost_price": 100, "current_price": 110},
    )

    res = client.get("/api/investments/allocation-detail", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_market_value"] == 5500.0
    assert data["allocations"][0]["asset_type"] == "ETF"
    assert data["allocations"][0]["return_pct"] == 10.0
    assert data["allocations"][0]["share_pct"] == 80.0
