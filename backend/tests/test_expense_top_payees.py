from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_top_expense_payees_ranking(client):
    token, _ = register_and_login(client, email="payees@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    for desc, amt in [("Fresh Mart", 80), ("fresh mart", 120), ("Coffee Corner", 15)]:
        client.post(
            "/api/transactions",
            headers=headers,
            json={"type": "expense", "category": "Groceries", "amount": amt, "transaction_date": today, "payment_method": "Card", "description": desc},
        )

    res = client.get("/api/expenses/top-payees?limit=5", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["count"] == 2
    assert data["payees"][0]["payee"].lower() == "fresh mart"
    assert data["payees"][0]["total_spent"] == 200.0
    assert data["payees"][0]["transaction_count"] == 2
    assert data["payees"][0]["average_charge"] == 100.0
