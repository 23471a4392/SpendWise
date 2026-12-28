import json
from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_end_to_end_full_user_lifecycle(client):
    # 1. Register & authenticate
    token, user = register_and_login(client, email="e2e_lifecycle@spendwise.test")
    headers = auth_headers(token)
    today = date.today()
    today_iso = today.isoformat()

    # 2. Update profile preferences
    prof = client.put(
        "/api/settings/profile",
        headers=headers,
        json={"currency": "USD", "date_format": "YYYY-MM-DD", "full_name": "E2E Tester"},
    )
    assert prof.status_code == 200
    assert prof.get_json()["user"]["full_name"] == "E2E Tester"

    # 3. Create custom expense category
    cat = client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Cloud Services", "type": "expense", "subcategories": "Hosting,Domains"},
    )
    assert cat.status_code == 201

    # 4. Add income & expense transactions
    inc = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "income",
            "category": "Salary",
            "amount": 5000,
            "transaction_date": today_iso,
            "payment_method": "Bank Transfer",
            "description": "Monthly Salary",
        },
    )
    assert inc.status_code == 201

    exp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": "expense",
            "category": "Cloud Services",
            "subcategory": "Hosting",
            "amount": 250,
            "transaction_date": today_iso,
            "payment_method": "Credit Card",
            "description": "Server Bill",
        },
    )
    assert exp.status_code == 201

    # 5. Create budget exceeded at 100%+ and verify notification created
    bud = client.post(
        "/api/budgets",
        headers=headers,
        json={"category": "Cloud Services", "month": today.month, "year": today.year, "limit_amount": 200},
    )
    assert bud.status_code == 201
    assert bud.get_json()["budget"]["utilization_pct"] == 125.0

    notifs = client.get("/api/notifications", headers=headers)
    assert notifs.status_code == 200
    assert any(n["type"] == "budget_alert" for n in notifs.get_json()["notifications"])

    # 6. Create savings goal & contribute to milestone
    goal = client.post(
        "/api/goals",
        headers=headers,
        json={
            "title": "Emergency Reserve",
            "category": "Emergency Fund",
            "target_amount": 1000,
            "current_amount": 500,
            "deadline": (today + timedelta(days=120)).isoformat(),
        },
    )
    assert goal.status_code == 201
    goal_id = goal.get_json()["goal"]["id"]

    contrib = client.post(
        f"/api/goals/{goal_id}/contribute",
        headers=headers,
        json={"amount": 500, "contribution_date": today_iso, "note": "Final top-up"},
    )
    assert contrib.status_code == 201
    assert contrib.get_json()["goal"]["status"] == "completed"

    # 7. Schedule recurring bill & mark paid
    rp = client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Fiber Internet",
            "payment_type": "Internet Bill",
            "category": "Utilities",
            "amount": 60,
            "frequency": "monthly",
            "next_due_date": today_iso,
        },
    )
    assert rp.status_code == 201
    rp_id = rp.get_json()["item"]["id"]

    pay_rp = client.post(f"/api/recurring/{rp_id}/pay", headers=headers, json={"paid_date": today_iso})
    assert pay_rp.status_code == 200

    # 8. Add loan & record EMI payment
    loan = client.post(
        "/api/debts",
        headers=headers,
        json={
            "name": "Laptop Loan",
            "principal_amount": 1200,
            "interest_rate": 8.0,
            "tenure_months": 12,
            "start_date": today_iso,
        },
    )
    assert loan.status_code == 201
    loan_id = loan.get_json()["loan"]["id"]

    pay_loan = client.post(f"/api/debts/{loan_id}/pay", headers=headers, json={"amount": 105, "payment_date": today_iso})
    assert pay_loan.status_code == 201
    assert pay_loan.get_json()["loan"]["remaining_balance"] < 1200

    # 9. Verify dashboard, analytics exports (CSV & PDF), and backup roundtrip
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.get_json()["kpis"]["total_income"] == 5000.0

    csv_res = client.get("/api/analytics/export/csv?granularity=monthly", headers=headers)
    assert csv_res.status_code == 200 and "text/csv" in csv_res.content_type

    pdf_res = client.get("/api/analytics/export/pdf?granularity=monthly", headers=headers)
    assert pdf_res.status_code == 200 and "application/pdf" in pdf_res.content_type

    backup_res = client.get("/api/settings/backup", headers=headers)
    assert backup_res.status_code == 200
    backup_data = json.loads(backup_res.data.decode("utf-8"))
    restore_res = client.post("/api/settings/restore", headers=headers, json=backup_data)
    assert restore_res.status_code == 200

    # 10. Logout revokes session token
    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200
    revoked = client.get("/api/auth/me", headers=headers)
    assert revoked.status_code == 401
