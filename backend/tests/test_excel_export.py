from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_excel_spreadsheetml_report_export(client):
    token, _ = register_and_login(client, email="excel_user@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 2500,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Bank Transfer",
            "description": "Payroll & Bonus <Q1>",
        },
    )

    res = client.get("/api/analytics/export/excel?granularity=monthly", headers=headers)
    assert res.status_code == 200
    assert "application/vnd.ms-excel" in res.content_type
    xml_text = res.data.decode("utf-8")
    assert 'ss:Name="Summary"' in xml_text
    assert 'ss:Name="Transactions"' in xml_text
    assert "Payroll &amp; Bonus &lt;Q1&gt;" in xml_text
