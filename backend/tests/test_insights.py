from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_financial_insights_engine_from_real_data(client):
    token_a, _ = register_and_login(client, email="insights_a@spendwise.test")
    token_b, _ = register_and_login(client, email="insights_b@spendwise.test")
    today = date.today().isoformat()

    # Empty state returns onboarding insight
    empty_res = client.get("/api/insights", headers=auth_headers(token_b)).get_json()
    assert empty_res["insight_count"] == 0

    # Seed income + concentrated expense
    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={"type": "income", "category": "Salary", "amount": 5000, "transaction_date": today, "payment_method": "Bank Transfer"},
    )
    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={"type": "expense", "category": "Housing", "amount": 1800, "transaction_date": today, "payment_method": "Bank Transfer"},
    )

    res = client.get("/api/insights", headers=auth_headers(token_a))
    assert res.status_code == 200
    body = res.get_json()
    assert body["insight_count"] >= 2
    ids = {i["id"] for i in body["insights"]}
    assert "strong-savings-rate" in ids
    assert "category-concentration" in ids
