from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_financial_health_score_pillars_and_runway(client):
    token, _ = register_and_login(client, email="healthy@spendwise.test")
    today = date.today().isoformat()

    # Empty state score
    empty_res = client.get("/api/health-score", headers=auth_headers(token))
    assert empty_res.status_code == 200
    assert empty_res.get_json()["score"] >= 0

    # Add strong income ($10,000), moderate expense ($2,000), and savings goal ($6,000) -> 7 months runway
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={
            "type": "income",
            "category": "Salary",
            "amount": 10000,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
        },
    )
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={
            "type": "expense",
            "category": "Housing",
            "amount": 2000,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
        },
    )
    client.post(
        "/api/goals",
        headers=auth_headers(token),
        json={"title": "Emergency Fund", "target_amount": 12000, "current_amount": 6000},
    )

    res = client.get("/api/health-score", headers=auth_headers(token))
    assert res.status_code == 200
    body = res.get_json()
    assert body["score"] >= 80.0
    assert body["grade"] == "Excellent"
    assert body["metrics"]["emergency_runway_months"] == 7.0
    assert len(body["pillars"]) == 4
