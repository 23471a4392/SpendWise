from datetime import date
from services.finance_calc import add_months
from tests.conftest import auth_headers, register_and_login


def test_category_spending_trend_slopes(client):
    token, _ = register_and_login(client, email="cattrend@spendwise.test")
    headers = auth_headers(token)

    base = date.today().replace(day=1)
    # Dining rises: 100 -> 200 -> 300 over 3 months
    for offset, amt in [(-2, 100), (-1, 200), (0, 300)]:
        d = add_months(base, offset).replace(day=10).isoformat()
        client.post(
            "/api/transactions",
            headers=headers,
            json={"type": "expense", "category": "Dining", "amount": amt, "transaction_date": d, "payment_method": "Card"},
        )

    res = client.get("/api/predictions/category-trends?months=3", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["months"] == 3
    row = data["categories"][0]
    assert row["category"] == "Dining"
    assert row["monthly_slope"] == 100.0
    assert row["direction"] == "rising"

    assert client.get("/api/predictions/category-trends?months=1", headers=headers).status_code == 400
