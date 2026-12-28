from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_net_worth_snapshot_capture_and_history(client):
    token_a, _ = register_and_login(client, email="nw_a@spendwise.test")
    token_b, _ = register_and_login(client, email="nw_b@spendwise.test")

    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={"type": "income", "category": "Salary", "amount": 6000, "transaction_date": date.today().isoformat(), "payment_method": "Bank Transfer"},
    )
    snap1 = client.post(
        "/api/net-worth/snapshots",
        headers=auth_headers(token_a),
        json={"snapshot_date": "2026-11-01", "note": "November baseline"},
    )
    assert snap1.status_code == 201
    assert snap1.get_json()["snapshot"]["net_worth"] == 6000.0

    # Add $2,000 more income -> live net worth = $8,000, delta = +$2,000
    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={"type": "income", "category": "Freelancing", "amount": 2000, "transaction_date": date.today().isoformat(), "payment_method": "Bank Transfer"},
    )
    hist = client.get("/api/net-worth/history", headers=auth_headers(token_a)).get_json()
    assert hist["current"]["net_worth"] == 8000.0
    assert hist["delta_since_first"] == 2000.0
    assert len(hist["snapshots"]) == 1

    # User B isolated
    hist_b = client.get("/api/net-worth/history", headers=auth_headers(token_b)).get_json()
    assert len(hist_b["snapshots"]) == 0
