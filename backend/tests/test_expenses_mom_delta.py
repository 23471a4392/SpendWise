from tests.conftest import auth_headers, register_and_login


def test_expense_category_mom_delta(client):
    token, _ = register_and_login(client, email="momd@spendwise.test")
    headers = auth_headers(token)

    client.post("/api/transactions", headers=headers, json={"type": "expense", "category": "Dining", "amount": 100, "transaction_date": "2026-01-15", "payment_method": "Card"})
    client.post("/api/transactions", headers=headers, json={"type": "expense", "category": "Dining", "amount": 150, "transaction_date": "2026-02-15", "payment_method": "Card"})

    res = client.get("/api/expenses/mom-delta?month=2&year=2026", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["previous"] == "2026-01"
    row = data["categories"][0]
    assert row["category"] == "Dining"
    assert row["diff"] == 50.0
    assert row["change_pct"] == 50.0
