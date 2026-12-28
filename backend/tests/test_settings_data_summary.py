from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_settings_account_data_summary(client):
    token, _ = register_and_login(client, email="dsumm@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "expense", "category": "Dining", "amount": 25, "transaction_date": date.today().isoformat(), "payment_method": "Card"},
    )
    client.post("/api/goals", headers=headers, json={"title": "Bike", "target_amount": 500})

    res = client.get("/api/settings/data-summary", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["transactions"] == 1
    assert data["receipts"] == 0
    assert data["savings_goals"] == 1
    assert data["loans"] == 0
