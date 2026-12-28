from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_smart_categorization_rules_lifecycle_and_apply(client):
    token, _ = register_and_login(client, email="rules_user@spendwise.test")
    headers = auth_headers(token)

    # Create two transactions with generic "Other" category
    tx1 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Other",
            "amount": 18.50,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Credit Card",
            "description": "Starbucks Morning Latte",
        },
    )
    assert tx1.status_code == 201
    tx1_id = tx1.get_json()["transaction"]["id"]

    tx2 = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Groceries",
            "amount": 65.00,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Debit Card",
            "description": "Uber Trip Downtown",
        },
    )
    assert tx2.status_code == 201
    tx2_id = tx2.get_json()["transaction"]["id"]

    # Create rules
    r1 = client.post(
        "/api/rules",
        headers=headers,
        json={
            "keyword": "starbucks",
            "match_field": "description",
            "tx_type": "expense",
            "target_category": "Dining",
            "target_subcategory": "Coffee",
            "priority": 20,
        },
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/rules",
        headers=headers,
        json={
            "keyword": "uber",
            "match_field": "description",
            "tx_type": "expense",
            "target_category": "Transport",
            "priority": 10,
        },
    )
    assert r2.status_code == 201
    r2_id = r2.get_json()["rule"]["id"]

    # Apply only to uncategorized ("Other")
    app1 = client.post("/api/rules/apply", headers=headers, json={"only_uncategorized": True})
    assert app1.status_code == 200
    assert app1.get_json()["updated_count"] == 1
    assert tx1_id in app1.get_json()["updated_ids"]

    # Apply to all matching
    app2 = client.post("/api/rules/apply", headers=headers, json={"only_uncategorized": False})
    assert app2.status_code == 200
    assert app2.get_json()["updated_count"] == 1
    assert tx2_id in app2.get_json()["updated_ids"]

    # Delete rule
    del_res = client.delete(f"/api/rules/{r2_id}", headers=headers)
    assert del_res.status_code == 200
