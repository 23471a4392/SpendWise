from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_debts_upcoming_emis_api(client):
    token, _ = register_and_login(client, email="uemi@spendwise.test")
    headers = auth_headers(token)

    soon = (date.today() + timedelta(days=5)).isoformat()
    later = (date.today() + timedelta(days=45)).isoformat()
    client.post("/api/debts", headers=headers, json={"name": "Soon Loan", "principal_amount": 1000, "interest_rate": 8.0, "tenure_months": 12, "emi_amount": 100, "next_due_date": soon})
    client.post("/api/debts", headers=headers, json={"name": "Later Loan", "principal_amount": 2000, "interest_rate": 8.0, "tenure_months": 24, "emi_amount": 120, "next_due_date": later})

    res = client.get("/api/debts/upcoming-emis?days=30", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["count"] == 1
    assert data["total_emi_due"] == 100.0
    assert data["emis"][0]["name"] == "Soon Loan"
