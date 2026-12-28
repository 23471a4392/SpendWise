from tests.conftest import auth_headers, register_and_login


def test_debt_payoff_avalanche_vs_snowball(client):
    token, _ = register_and_login(client, email="payoff@spendwise.test")
    headers = auth_headers(token)

    # Small low-APR loan + larger high-APR loan
    l1 = client.post(
        "/api/debts",
        headers=headers,
        json={
            "name": "Small Store Card",
            "principal_amount": 1000,
            "interest_rate": 6.0,
            "tenure_months": 12,
            "emi_amount": 90,
        },
    )
    assert l1.status_code == 201

    l2 = client.post(
        "/api/debts",
        headers=headers,
        json={
            "name": "High APR Credit Line",
            "principal_amount": 5000,
            "interest_rate": 24.0,
            "tenure_months": 24,
            "emi_amount": 265,
        },
    )
    assert l2.status_code == 201

    plan_res = client.get("/api/debts/payoff-plan?extra_monthly=200", headers=headers)
    assert plan_res.status_code == 200
    data = plan_res.get_json()
    assert data["active_loans_count"] == 2
    assert data["avalanche"]["total_interest"] <= data["snowball"]["total_interest"]
    assert data["avalanche"]["payoff_order"][0] in ("Small Store Card", "High APR Credit Line")
    assert data["snowball"]["payoff_order"][0] == "Small Store Card"

    bad = client.get("/api/debts/payoff-plan?extra_monthly=-50", headers=headers)
    assert bad.status_code == 400
