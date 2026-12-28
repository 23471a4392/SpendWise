from tests.conftest import auth_headers, register_and_login


def test_merchant_analytics_ranking_recurring_and_filters(client):
    token_a, _ = register_and_login(client, email="merchant_a@spendwise.test")
    token_b, _ = register_and_login(client, email="merchant_b@spendwise.test")

    entries = [
        {"type": "expense", "category": "Food & Dining", "amount": 120.0, "transaction_date": "2026-10-05", "payment_method": "Credit Card", "description": "Whole Foods Market #104"},
        {"type": "expense", "category": "Food & Dining", "amount": 140.0, "transaction_date": "2026-11-06", "payment_method": "Credit Card", "description": "Whole Foods Market"},
        {"type": "expense", "category": "Utilities", "amount": 85.0, "transaction_date": "2026-11-10", "payment_method": "Bank Transfer", "description": "Comcast Fiber"},
        {"type": "expense", "category": "Shopping", "amount": 400.0, "transaction_date": "2026-12-01", "payment_method": "Credit Card", "description": "Apple Store"},
    ]
    for e in entries:
        client.post("/api/transactions", headers=auth_headers(token_a), json=e)

    # Full summary
    res = client.get("/api/merchants", headers=auth_headers(token_a))
    assert res.status_code == 200
    body = res.get_json()
    assert body["summary"]["unique_merchants"] == 3
    assert body["summary"]["top_merchant"] == "Apple Store"
    assert body["summary"]["top_merchant_spend"] == 400.0
    assert body["summary"]["recurring_merchants"] == 1  # Whole Foods across 2 months

    # Category filter
    cat_res = client.get("/api/merchants?category=Food+%26+Dining", headers=auth_headers(token_a)).get_json()
    assert cat_res["summary"]["unique_merchants"] == 1
    assert cat_res["merchants"][0]["total_spent"] == 260.0

    # Invalid date range rejected
    bad_res = client.get("/api/merchants?start_date=2026-12-10&end_date=2026-11-01", headers=auth_headers(token_a))
    assert bad_res.status_code == 400

    # User B isolated
    b_res = client.get("/api/merchants", headers=auth_headers(token_b)).get_json()
    assert b_res["summary"]["unique_merchants"] == 0
