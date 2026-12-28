from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_income_annualized_run_rate_api(client):
    token, _ = register_and_login(client, email="runrate@spendwise.test")
    headers = auth_headers(token)

    client.post(
        "/api/income/sources",
        headers=headers,
        json={"name": "Day Job", "category": "Salary", "expected_monthly_amount": 4000, "pay_frequency": "monthly"},
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={"type": "income", "category": "Salary", "amount": 9000, "transaction_date": date.today().isoformat(), "payment_method": "Bank Transfer"},
    )

    res = client.get("/api/income/run-rate", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["active_source_count"] == 1
    assert data["expected_annual_run_rate"] == 48000.0
    assert data["trailing_3m_avg_monthly"] == 3000.0
    assert data["monthly_variance"] == -1000.0
