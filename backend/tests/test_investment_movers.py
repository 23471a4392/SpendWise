from tests.conftest import auth_headers, register_and_login


def test_investment_portfolio_movers_ranking(client):
    token, _ = register_and_login(client, email="movers@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/investments",
        headers=headers,
        json={"symbol": "WIN", "name": "Winner", "asset_type": "Equity", "quantity": 10, "avg_cost_price": 100, "current_price": 150},
    )
    client.post(
        "/api/investments",
        headers=headers,
        json={"symbol": "LOSE", "name": "Loser", "asset_type": "Equity", "quantity": 10, "avg_cost_price": 100, "current_price": 80},
    )

    res = client.get("/api/investments/movers", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["holdings_count"] == 2
    assert data["top_gainers"][0]["symbol"] == "WIN"
    assert data["top_gainers"][0]["unrealized_gain_loss_pct"] == 50.0
    assert data["top_losers"][0]["symbol"] == "LOSE"
    assert data["top_losers"][0]["unrealized_gain_loss_pct"] == -20.0
