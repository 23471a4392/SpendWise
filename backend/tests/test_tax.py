from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_tax_estimator_progressive_brackets_and_deductions(client):
    token_a, _ = register_and_login(client, email="taxpayer@spendwise.test")
    token_b, _ = register_and_login(client, email="other_tax@spendwise.test")
    year = date.today().year

    # Seed $80,000 income + $18,000 Healthcare deductible expenses (exceeds $14,600 standard deduction)
    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={
            "type": "income",
            "category": "Salary",
            "amount": 80000,
            "transaction_date": f"{year}-06-15",
            "payment_method": "Bank Transfer",
        },
    )
    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={
            "type": "expense",
            "category": "Healthcare",
            "amount": 18000,
            "transaction_date": f"{year}-07-10",
            "payment_method": "Credit Card",
        },
    )

    res = client.get(f"/api/tax/estimate?year={year}&filing_status=single", headers=auth_headers(token_a))
    assert res.status_code == 200
    data = res.get_json()
    assert data["gross_income"] == 80000.0
    assert data["itemized_deductions"] == 18000.0
    assert data["recommended_deduction_method"] == "itemized"
    assert data["taxable_income"] == 62000.0
    assert data["estimated_annual_tax"] > 0
    assert len(data["quarterly_schedule"]) == 4

    # User B has zero income -> zero tax
    res_b = client.get(f"/api/tax/estimate?year={year}&filing_status=single", headers=auth_headers(token_b))
    assert res_b.status_code == 200
    assert res_b.get_json()["estimated_annual_tax"] == 0.0
