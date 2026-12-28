from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_income_yoy_comparison(client):
    token, _ = register_and_login(client, email="yoy_inc@spendwise.test")
    headers = auth_headers(token)

    today = date.today()
    prev_year_date = today.replace(year=today.year - 1).isoformat()

    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 5000,
            "transaction_date": prev_year_date,
            "payment_method": "Bank Transfer",
            "description": "Prior Year Salary",
        },
    )
    client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 6000,
            "transaction_date": today.isoformat(),
            "payment_method": "Bank Transfer",
            "description": "Current Year Salary",
        },
    )

    res = client.get("/api/income/comparison", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["current_ytd_total"] == 6000.0
    assert data["previous_ytd_total"] == 5000.0
    assert data["yoy_growth_pct"] == 20.0
    assert data["by_category"][0]["category"] == "Salary"
