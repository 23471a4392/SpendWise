from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_transaction_hygiene_audit_api(client):
    token, _ = register_and_login(client, email="txaudit@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "expense", "category": "Groceries", "amount": 50, "transaction_date": today, "payment_method": "Card", "description": "Fresh Food"},
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "expense", "category": "Other", "amount": 20, "transaction_date": today, "payment_method": "Cash", "description": ""},
    )

    res = client.get("/api/transactions/audit", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_transactions"] == 2
    assert data["missing_receipt_count"] == 2
    assert data["missing_description_count"] == 1
    assert data["uncategorized_count"] == 1
    assert data["quality_score_pct"] == 50.0
