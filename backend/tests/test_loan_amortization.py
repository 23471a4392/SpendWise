from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_loan_amortization_schedule_api(client):
    token, _ = register_and_login(client, email="amort@spendwise.test")
    headers = auth_headers(token)

    create = client.post(
        "/api/debts",
        headers=headers,
        json={
            "name": "Auto Loan",
            "principal_amount": 1200,
            "interest_rate": 12.0,
            "tenure_months": 12,
            "start_date": date.today().isoformat(),
        },
    )
    assert create.status_code == 201
    loan_id = create.get_json()["loan"]["id"]

    res = client.get(f"/api/debts/{loan_id}/schedule", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["installment_count"] == 12
    assert data["total_interest"] > 0
    assert abs(data["total_principal"] - 1200.0) < 0.5
    assert data["schedule"][-1]["remaining_balance"] == 0.0
