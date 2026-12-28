from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_investment_dividend_analytics_api(client):
    token, _ = register_and_login(client, email="divapi@spendwise.test")
    headers = auth_headers(token)

    h_res = client.post(
        "/api/investments",
        headers=headers,
        json={
            "symbol": "SCHD",
            "name": "Dividend ETF",
            "asset_type": "ETF",
            "quantity": 10,
            "avg_cost_price": 100,
            "current_price": 105,
        },
    )
    assert h_res.status_code == 201
    holding_id = h_res.get_json()["holding"]["id"]

    t_res = client.post(
        f"/api/investments/{holding_id}/trade",
        headers=headers,
        json={"action": "dividend", "total_amount": 40.0, "trade_date": date.today().isoformat()},
    )
    assert t_res.status_code == 201

    res = client.get("/api/investments/dividends", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_dividends"] == 40.0
    assert data["payout_count"] == 1
    assert data["yield_on_cost_pct"] == 4.0
    assert data["by_symbol"][0]["symbol"] == "SCHD"
