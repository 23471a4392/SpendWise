from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_bulk_transaction_update_delete_and_isolation(client):
    token_a, _ = register_and_login(client, email="bulk_a@spendwise.test")
    token_b, _ = register_and_login(client, email="bulk_b@spendwise.test")

    tx_ids = []
    for i in range(3):
        res = client.post(
            "/api/transactions",
            headers=auth_headers(token_a),
            json={
                "type": "expense",
                "category": "Shopping",
                "amount": 25.0 + i,
                "transaction_date": date.today().isoformat(),
                "payment_method": "Cash",
                "description": f"Item {i}",
            },
        )
        tx_ids.append(res.get_json()["transaction"]["id"])

    # Bulk update category & payment method for first 2
    upd = client.post(
        "/api/transactions/bulk-update",
        headers=auth_headers(token_a),
        json={"ids": tx_ids[:2], "category": "Food & Dining", "payment_method": "Debit Card"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["updated_count"] == 2

    # User B cannot bulk-delete User A's transactions
    bad_del = client.post(
        "/api/transactions/bulk-delete",
        headers=auth_headers(token_b),
        json={"ids": tx_ids},
    )
    assert bad_del.status_code == 200
    assert bad_del.get_json()["deleted_count"] == 0

    # User A bulk-deletes first 2
    del_res = client.post(
        "/api/transactions/bulk-delete",
        headers=auth_headers(token_a),
        json={"ids": tx_ids[:2]},
    )
    assert del_res.status_code == 200
    assert del_res.get_json()["deleted_count"] == 2

    rem = client.get("/api/transactions", headers=auth_headers(token_a)).get_json()
    assert rem["total"] == 1
