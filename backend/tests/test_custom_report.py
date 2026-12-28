from tests.conftest import auth_headers, register_and_login


def test_custom_report_builder_filters_and_exports(client):
    token, _ = register_and_login(client, email="custom_rep@spendwise.test")

    txs = [
        {"type": "income", "category": "Salary", "amount": 4000, "transaction_date": "2026-12-01", "payment_method": "Bank Transfer", "description": "Payroll"},
        {"type": "expense", "category": "Food & Dining", "amount": 75, "transaction_date": "2026-12-05", "payment_method": "Credit Card", "description": "Dinner"},
        {"type": "expense", "category": "Shopping", "amount": 320, "transaction_date": "2026-12-08", "payment_method": "Credit Card", "description": "Monitor"},
    ]
    for tx in txs:
        client.post("/api/transactions", headers=auth_headers(token), json=tx)

    # Filter by expense + min_amount 100
    res = client.post(
        "/api/analytics/custom-report",
        headers=auth_headers(token),
        json={"type": "expense", "min_amount": 100, "categories": ["Shopping"]},
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["summary"]["transaction_count"] == 1
    assert body["summary"]["total_expense"] == 320.0

    # Export custom PDF & CSV
    pdf_res = client.post(
        "/api/analytics/custom-report/export/pdf",
        headers=auth_headers(token),
        json={"title": "December High-Value Shopping", "type": "expense", "min_amount": 100},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")

    csv_res = client.post(
        "/api/analytics/custom-report/export/csv",
        headers=auth_headers(token),
        json={"type": "expense", "min_amount": 100},
    )
    assert csv_res.status_code == 200
    assert b"Monitor" in csv_res.data
