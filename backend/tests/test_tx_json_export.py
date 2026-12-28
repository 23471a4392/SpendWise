import json
from tests.conftest import auth_headers, register_and_login


def test_transactions_filtered_json_export(client):
    token, _ = register_and_login(client, email="txjson@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "income", "category": "Salary", "amount": 2000, "transaction_date": "2026-05-01", "payment_method": "Bank Transfer"},
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "expense", "category": "Dining", "amount": 55, "transaction_date": "2026-05-02", "payment_method": "Card"},
    )

    res = client.get("/api/transactions/export/json?type=expense&category=Dining", headers=headers)
    assert res.status_code == 200
    assert "application/json" in res.content_type
    data = json.loads(res.data.decode("utf-8"))
    assert data["count"] == 1
    assert data["transactions"][0]["amount"] == 55.0
