from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_debt_paid_off_history_summary(client):
    token, _ = register_and_login(client, email="dhist@spendwise.test")
    headers = auth_headers(token)

    cr = client.post(
        "/api/debts",
        headers=headers,
        json={"name": "Micro Loan", "principal_amount": 500, "interest_rate": 12.0, "tenure_months": 6},
    )
    loan_id = cr.get_json()["loan"]["id"]

    pay = client.post(
        f"/api/debts/{loan_id}/pay",
        headers=headers,
        json={"amount": 505, "payment_date": date.today().isoformat()},
    )
    assert pay.status_code == 201

    hist = client.get("/api/debts/history", headers=headers)
    assert hist.status_code == 200
    data = hist.get_json()
    assert data["paid_off_count"] == 1
    assert data["payment_count"] == 1
    assert data["total_principal_paid"] == 500.0
    assert data["total_interest_paid"] == 5.0
