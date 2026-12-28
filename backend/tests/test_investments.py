from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_investment_portfolio_trades_and_net_worth(client):
    token_a, _ = register_and_login(client, email="investor@spendwise.test")
    token_b, _ = register_and_login(client, email="other@spendwise.test")

    # Seed cash income & loan debt to verify full Net Worth formula
    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={
            "type": "income",
            "category": "Salary",
            "amount": 5000,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Bank Transfer",
        },
    )
    client.post(
        "/api/debts",
        headers=auth_headers(token_a),
        json={
            "name": "Equipment Loan",
            "principal_amount": 2000,
            "interest_rate": 6.0,
            "tenure_months": 12,
            "start_date": date.today().isoformat(),
        },
    )

    # Create holding: 10 units @ $100 cost, $120 current
    h_res = client.post(
        "/api/investments",
        headers=auth_headers(token_a),
        json={
            "symbol": "VTI",
            "name": "Vanguard Total Stock ETF",
            "asset_type": "ETF",
            "quantity": 10,
            "avg_cost_price": 100,
            "current_price": 120,
        },
    )
    assert h_res.status_code == 201
    holding = h_res.get_json()["holding"]
    assert holding["market_value"] == 1200.0
    assert holding["unrealized_gain_loss"] == 200.0

    # Buy 10 more @ $140 -> weighted avg cost = $120, qty = 20, market_value = 20 * 140 = 2800
    buy_res = client.post(
        f"/api/investments/{holding['id']}/trade",
        headers=auth_headers(token_a),
        json={"action": "buy", "quantity": 10, "unit_price": 140},
    )
    assert buy_res.status_code == 201
    updated = buy_res.get_json()["holding"]
    assert updated["quantity"] == 20.0
    assert updated["avg_cost_price"] == 120.0
    assert updated["market_value"] == 2800.0

    # Oversell rejected
    bad_sell = client.post(
        f"/api/investments/{holding['id']}/trade",
        headers=auth_headers(token_a),
        json={"action": "sell", "quantity": 99, "unit_price": 140},
    )
    assert bad_sell.status_code == 400

    # Dividend recorded
    div_res = client.post(
        f"/api/investments/{holding['id']}/trade",
        headers=auth_headers(token_a),
        json={"action": "dividend", "total_amount": 45.5},
    )
    assert div_res.status_code == 201

    # Portfolio & Net Worth check: cash 5000 + investments 2800 - debt 2000 = 5800
    pf = client.get("/api/investments", headers=auth_headers(token_a)).get_json()
    assert pf["summary"]["total_market_value"] == 2800.0
    assert pf["summary"]["total_dividends"] == 45.5
    assert pf["net_worth"]["net_worth"] == 5800.0

    # User isolation
    pf_b = client.get("/api/investments", headers=auth_headers(token_b)).get_json()
    assert pf_b["summary"]["holdings_count"] == 0
