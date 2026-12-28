from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_recurring_annualized_cost_breakdown(client):
    token, _ = register_and_login(client, email="rannual@spendwise.test")
    headers = auth_headers(token)
    today = date.today().isoformat()

    for title, cat, amt, freq in [
        ("Rent", "Housing", 1000, "monthly"),
        ("Domain", "Utilities", 120, "yearly"),
        ("Insurance", "Health", 300, "quarterly"),
    ]:
        client.post(
            "/api/recurring",
            headers=headers,
            json={"title": title, "payment_type": "Custom", "category": cat, "amount": amt, "frequency": freq, "next_due_date": today},
        )

    res = client.get("/api/recurring/annual-cost", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["active_count"] == 3
    assert data["total_annual_cost"] == 13320.0
    assert data["monthly_equivalent"] == 1110.0
    assert data["by_category"][0]["category"] == "Housing"
