from tests.conftest import auth_headers, register_and_login


def test_multi_account_wallets_and_transfers(client):
    token_a, _ = register_and_login(client, email="acct_a@spendwise.test")
    token_b, _ = register_and_login(client, email="acct_b@spendwise.test")

    a1 = client.post(
        "/api/accounts",
        headers=auth_headers(token_a),
        json={"name": "Main Checking", "account_type": "Checking", "institution": "Chase", "last4": "4412", "balance": 2500.0},
    )
    a2 = client.post(
        "/api/accounts",
        headers=auth_headers(token_a),
        json={"name": "High-Yield Savings", "account_type": "Savings", "institution": "Ally", "last4": "9011", "balance": 5000.0},
    )
    assert a1.status_code == 201 and a2.status_code == 201
    id1 = a1.get_json()["account"]["id"]
    id2 = a2.get_json()["account"]["id"]

    # Transfer $500 from Checking -> Savings
    tr = client.post(
        "/api/accounts/transfer",
        headers=auth_headers(token_a),
        json={"from_account_id": id1, "to_account_id": id2, "amount": 500, "note": "Monthly sweep"},
    )
    assert tr.status_code == 201
    assert tr.get_json()["from_account"]["balance"] == 2000.0
    assert tr.get_json()["to_account"]["balance"] == 5500.0

    # Same-account transfer rejected
    bad_tr = client.post(
        "/api/accounts/transfer",
        headers=auth_headers(token_a),
        json={"from_account_id": id1, "to_account_id": id1, "amount": 100},
    )
    assert bad_tr.status_code == 400

    # User B isolated
    ov_b = client.get("/api/accounts", headers=auth_headers(token_b)).get_json()
    assert ov_b["summary"]["total_accounts"] == 0
