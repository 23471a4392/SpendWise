from tests.conftest import auth_headers, register_and_login


def test_loan_lump_sum_prepayment_simulator(client):
    token, _ = register_and_login(client, email="prepay@spendwise.test")
    headers = auth_headers(token)

    cr = client.post(
        "/api/debts",
        headers=headers,
        json={"name": "Personal Loan", "principal_amount": 5000, "interest_rate": 12.0, "tenure_months": 24},
    )
    assert cr.status_code == 201
    loan_id = cr.get_json()["loan"]["id"]

    sim = client.post(f"/api/debts/{loan_id}/prepay-simulate", headers=headers, json={"lump_sum_amount": 1500})
    assert sim.status_code == 200
    data = sim.get_json()
    assert data["months_saved"] > 0
    assert data["interest_saved"] > 0
    assert data["projected_months"] < data["baseline_months"]
    assert data["projected_interest"] < data["baseline_interest"]

    bad = client.post(f"/api/debts/{loan_id}/prepay-simulate", headers=headers, json={"lump_sum_amount": -100})
    assert bad.status_code == 400
