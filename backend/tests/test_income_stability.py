from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_income_stability_and_diversification_api(client):
    token, _ = register_and_login(client, email="incstab@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    for cat, amt in [("Salary", 2000), ("Freelancing", 2000)]:
        client.post(
            "/api/transactions",
            headers=headers,
            json={
                "type": "income",
                "category": cat,
                "amount": amt,
                "transaction_date": today,
                "payment_method": "Bank Transfer",
                "description": cat,
            },
        )

    res = client.get("/api/income/stability", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["source_count"] == 2
    assert data["hhi"] == 0.5
    assert data["diversification_score"] == 50.0
    assert data["label"] == "Diversified"
