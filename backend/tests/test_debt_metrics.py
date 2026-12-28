from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_debt_metrics_dti_and_weighted_apr(client):
    token, _ = register_and_login(client, email="dmetric@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 4000,
            "transaction_date": today,
            "payment_method": "Bank Transfer",
            "description": "Salary",
        },
    )
    client.post(
        "/api/debts",
        headers=headers,
        json={"name": "Loan A", "principal_amount": 3000, "interest_rate": 10.0, "tenure_months": 12, "emi_amount": 300},
    )
    client.post(
        "/api/debts",
        headers=headers,
        json={"name": "Loan B", "principal_amount": 1000, "interest_rate": 20.0, "tenure_months": 12, "emi_amount": 100},
    )

    res = client.get("/api/debts/metrics", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_remaining_debt"] == 4000.0
    assert data["total_monthly_emi"] == 400.0
    assert data["weighted_avg_apr"] == 12.5
    assert data["debt_to_income_pct"] == 10.0
