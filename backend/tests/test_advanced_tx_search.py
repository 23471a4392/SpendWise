from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_advanced_transaction_amount_and_receipt_filters(client):
    token, _ = register_and_login(client, email="adv_tx@spendwise.test")
    headers = auth_headers(token)

    for amt, desc in [(15.0, "Coffee"), (75.0, "Groceries"), (250.0, "Flight")]:
        res = client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "expense",
                "category": "Other",
                "amount": amt,
                "transaction_date": date.today().isoformat(),
                "payment_method": "Card",
                "description": desc,
            },
        )
        assert res.status_code == 201

    res_range = client.get("/api/transactions?min_amount=50&max_amount=100", headers=headers)
    assert res_range.status_code == 200
    items = res_range.get_json()["items"]
    assert len(items) == 1
    assert items[0]["description"] == "Groceries"

    res_no_receipt = client.get("/api/transactions?has_receipt=false", headers=headers)
    assert res_no_receipt.status_code == 200
    assert res_no_receipt.get_json()["total"] == 3

    res_with_receipt = client.get("/api/transactions?has_receipt=true", headers=headers)
    assert res_with_receipt.status_code == 200
    assert res_with_receipt.get_json()["total"] == 0

    bad = client.get("/api/transactions?min_amount=200&max_amount=50", headers=headers)
    assert bad.status_code == 400
