from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_spending_anomalies_z_score_detection(client):
    token, _ = register_and_login(client, email="anomaly@spendwise.test")
    headers = auth_headers(token)

    today = date.today().isoformat()
    # Normal dining expenses + 1 large spike
    for amt, desc in [(15, "Lunch 1"), (18, "Lunch 2"), (16, "Lunch 3"), (17, "Lunch 4"), (220, "Banquet Dinner")]:
        res = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Dining",
                "amount": amt,
                "transaction_date": today,
                "payment_method": "Card",
                "description": desc,
            },
        )
        assert res.status_code == 201

    res = client.get("/api/expenses/anomalies?months=3&z_threshold=1.5", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["summary"]["total_flagged"] == 1
    assert data["anomalies"][0]["description"] == "Banquet Dinner"
    assert data["anomalies"][0]["amount"] == 220.0

    bad = client.get("/api/expenses/anomalies?months=0", headers=headers)
    assert bad.status_code == 400
