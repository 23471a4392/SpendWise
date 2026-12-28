from tests.conftest import auth_headers, register_and_login


def test_csv_statement_preview_duplicate_detection_and_commit(client):
    token, _ = register_and_login(client, email="importer@spendwise.test")

    # Seed one existing transaction to test duplicate detection
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={
            "type": "expense",
            "category": "Food & Dining",
            "amount": 42.50,
            "transaction_date": "2026-12-01",
            "payment_method": "Debit Card",
            "description": "Trader Joes Grocery",
        },
    )

    csv_payload = (
        "Date,Description,Amount\n"
        "2026-12-01,Trader Joes Grocery,-42.50\n"
        "12/05/2026,Acme Payroll Direct Deposit,3200.00\n"
        "2026-12-06,Netflix Streaming,-15.99\n"
        "bad-date,Broken Row,-10.00\n"
    )

    prev = client.post(
        "/api/imports/preview",
        headers=auth_headers(token),
        json={"csv_text": csv_payload, "payment_method": "Debit Card"},
    )
    assert prev.status_code == 200
    body = prev.get_json()
    assert body["total_parsed"] == 3
    assert body["duplicate_count"] == 1
    assert body["skipped_count"] == 1

    # Commit skipping duplicates -> imports 2 new rows
    commit = client.post(
        "/api/imports/commit",
        headers=auth_headers(token),
        json={"rows": body["rows"], "skip_duplicates": True},
    )
    assert commit.status_code == 201
    c_body = commit.get_json()
    assert c_body["imported_count"] == 2
    assert c_body["skipped_duplicates"] == 1

    # Verify total ledger now has 3 transactions
    txs = client.get("/api/transactions", headers=auth_headers(token)).get_json()
    assert txs["total"] == 3
