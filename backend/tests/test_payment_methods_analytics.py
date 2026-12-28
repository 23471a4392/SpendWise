from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_payment_methods_distribution_analytics(client):
    token, _ = register_and_login(client, email="pmstats@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    for pm, amt in [("Credit Card", 120), ("Credit Card", 80), ("UPI", 50)]:
        res = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Shopping",
                "amount": amt,
                "transaction_date": today,
                "payment_method": pm,
                "description": f"Buy via {pm}",
            },
        )
        assert res.status_code == 201

    res = client.get("/api/analytics/payment-methods", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["grand_total"] == 250.0
    assert data["methods"][0]["payment_method"] == "Credit Card"
    assert data["methods"][0]["transaction_count"] == 2
    assert data["methods"][0]["average_ticket"] == 100.0
    assert data["methods"][0]["share_pct"] == 80.0
