import io
from datetime import date, timedelta
from extensions import db
from models.user import User
from services.finance_calc import add_months, calculate_emi, calculate_payment_split
from tests.conftest import auth_headers, register_and_login


def test_authentication_and_session_lifecycle(client):
    # Weak password rejected
    res_weak = client.post(
        "/api/auth/register",
        json={"full_name": "Test User", "email": "bad@test.com", "password": "weak"},
    )
    assert res_weak.status_code == 400

    # Valid registration
    token, user = register_and_login(client, email="maya@spendwise.test")
    assert user["email"] == "maya@spendwise.test"
    assert user["role"] == "user"

    # Protected route works with token
    me_res = client.get("/api/auth/me", headers=auth_headers(token))
    assert me_res.status_code == 200
    assert len(me_res.get_json()["sessions"]) == 1

    # Logout revokes session
    out_res = client.post("/api/auth/logout", headers=auth_headers(token))
    assert out_res.status_code == 200

    # Revoked token is rejected
    me_after = client.get("/api/auth/me", headers=auth_headers(token))
    assert me_after.status_code == 401

    # Forgot & Reset password workflow
    fp_res = client.post("/api/auth/forgot-password", json={"email": "maya@spendwise.test"})
    assert fp_res.status_code == 200
    reset_token = fp_res.get_json().get("reset_token")
    assert reset_token

    rp_res = client.post(
        "/api/auth/reset-password",
        json={
            "email": "maya@spendwise.test",
            "token": reset_token,
            "new_password": "NewPassword456",
        },
    )
    assert rp_res.status_code == 200

    # Old password fails, new password succeeds
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "maya@spendwise.test", "password": "Password123"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/auth/login",
        json={"email": "maya@spendwise.test", "password": "NewPassword456"},
    )
    assert good_login.status_code == 200


def test_transaction_crud_receipt_and_user_isolation(client):
    token_a, _ = register_and_login(client, email="usera@spendwise.test")
    token_b, _ = register_and_login(client, email="userb@spendwise.test")

    # API validation: negative amount rejected
    bad_tx = client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={
            "type": "expense",
            "category": "Food & Dining",
            "amount": -50,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Cash",
        },
    )
    assert bad_tx.status_code == 400

    # Create transaction with multipart receipt upload
    receipt_bytes = (io.BytesIO(b"%PDF-1.4\n%receipt"), "receipt.pdf")
    create_res = client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        data={
            "type": "expense",
            "category": "Food & Dining",
            "subcategory": "Groceries",
            "amount": "142.50",
            "transaction_date": date.today().isoformat(),
            "payment_method": "Debit Card",
            "description": "Weekly market haul",
            "receipt": receipt_bytes,
        },
        content_type="multipart/form-data",
    )
    assert create_res.status_code == 201
    tx = create_res.get_json()["transaction"]
    assert tx["amount"] == 142.5
    assert tx["has_receipt"] is True

    # Download receipt for User A succeeds, User B is blocked (404)
    rcpt_a = client.get(f"/api/transactions/{tx['id']}/receipt", headers=auth_headers(token_a))
    assert rcpt_a.status_code == 200
    rcpt_b = client.get(f"/api/transactions/{tx['id']}/receipt", headers=auth_headers(token_b))
    assert rcpt_b.status_code == 404

    # Edit transaction
    upd_res = client.put(
        f"/api/transactions/{tx['id']}",
        headers=auth_headers(token_a),
        json={"amount": 160.0, "description": "Updated market haul"},
    )
    assert upd_res.status_code == 200
    assert upd_res.get_json()["transaction"]["amount"] == 160.0

    # Filter & search
    list_res = client.get(
        "/api/transactions?search=Updated&type=expense",
        headers=auth_headers(token_a),
    )
    assert list_res.status_code == 200
    assert list_res.get_json()["total"] == 1

    # User B cannot see or delete User A's transaction
    list_b = client.get("/api/transactions", headers=auth_headers(token_b))
    assert list_b.get_json()["total"] == 0
    del_b = client.delete(f"/api/transactions/{tx['id']}", headers=auth_headers(token_b))
    assert del_b.status_code == 404

    # Delete by User A
    del_a = client.delete(f"/api/transactions/{tx['id']}", headers=auth_headers(token_a))
    assert del_a.status_code == 200


def test_budget_calculations_and_threshold_notifications(client):
    token, _ = register_and_login(client, email="budget@spendwise.test")
    today = date.today()

    # Create monthly budget of 400 for Food & Dining
    b_res = client.post(
        "/api/budgets",
        headers=auth_headers(token),
        json={
            "category": "Food & Dining",
            "month": today.month,
            "year": today.year,
            "limit_amount": 400,
        },
    )
    assert b_res.status_code == 201

    # Duplicate budget rejected
    dup_res = client.post(
        "/api/budgets",
        headers=auth_headers(token),
        json={
            "category": "Food & Dining",
            "month": today.month,
            "year": today.year,
            "limit_amount": 500,
        },
    )
    assert dup_res.status_code == 409

    # Add 310 expense (77.5% -> triggers 75% alert)
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={
            "type": "expense",
            "category": "Food & Dining",
            "amount": 310,
            "transaction_date": today.isoformat(),
            "payment_method": "Credit Card",
        },
    )

    list_b = client.get(
        f"/api/budgets?month={today.month}&year={today.year}",
        headers=auth_headers(token),
    ).get_json()
    assert list_b["budgets"][0]["spent_amount"] == 310.0
    assert list_b["budgets"][0]["remaining_amount"] == 90.0
    assert list_b["budgets"][0]["utilization_pct"] == 77.5
    assert list_b["budgets"][0]["status"] == "warning"

    # Add 100 more -> 410 total (102.5% -> exceeded)
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={
            "type": "expense",
            "category": "Food & Dining",
            "amount": 100,
            "transaction_date": today.isoformat(),
            "payment_method": "Credit Card",
        },
    )

    notif_res = client.get("/api/notifications", headers=auth_headers(token)).get_json()
    titles = [n["title"] for n in notif_res["notifications"]]
    assert any("Budget Exceeded: Food & Dining" in t for t in titles)


def test_income_expense_dashboard_and_forecasting(client):
    token, _ = register_and_login(client, email="forecast@spendwise.test")
    today = date.today().replace(day=15)

    # Empty state forecast explains insufficient data
    empty_pred = client.get("/api/predictions", headers=auth_headers(token)).get_json()
    assert empty_pred["has_sufficient_data"] is False
    assert empty_pred["months_of_history"] == 0

    # Add income source
    src_res = client.post(
        "/api/income/sources",
        headers=auth_headers(token),
        json={
            "name": "Primary Engineering Salary",
            "category": "Salary",
            "expected_monthly_amount": 5000,
        },
    )
    assert src_res.status_code == 201

    # Seed 4 months of real income & expenses
    monthly_expenses = [1200, 1300, 1400, 1500]
    for idx, exp_amt in enumerate(monthly_expenses):
        m_date = add_months(today, -(3 - idx))
        client.post(
            "/api/transactions",
            headers=auth_headers(token),
            json={
                "type": "income",
                "category": "Salary",
                "amount": 5000,
                "transaction_date": m_date.isoformat(),
                "payment_method": "Bank Transfer",
                "description": "Monthly salary",
            },
        )
        client.post(
            "/api/transactions",
            headers=auth_headers(token),
            json={
                "type": "expense",
                "category": "Utilities",
                "amount": exp_amt,
                "transaction_date": m_date.isoformat(),
                "payment_method": "Bank Transfer",
                "description": "Monthly bills",
            },
        )

    # Add an unusual spike expense in current month
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={
            "type": "expense",
            "category": "Utilities",
            "amount": 4800,
            "transaction_date": today.isoformat(),
            "payment_method": "Credit Card",
            "description": "Emergency HVAC replacement",
        },
    )

    # Verify Income Summary
    inc_sum = client.get("/api/income/summary", headers=auth_headers(token)).get_json()
    assert inc_sum["total_income"] == 20000.0
    assert inc_sum["expected_monthly_total"] == 5000.0

    # Verify Expense Summary & Unusual Expense Detection
    exp_sum = client.get(
        f"/api/expenses/summary?month={today.month}&year={today.year}",
        headers=auth_headers(token),
    ).get_json()
    assert exp_sum["month_total"] == 6300.0
    assert len(exp_sum["unusual_expenses"]) >= 1
    assert exp_sum["unusual_expenses"][0]["amount"] == 4800.0

    # Verify Statistical Forecast
    pred = client.get("/api/predictions", headers=auth_headers(token)).get_json()
    assert pred["has_sufficient_data"] is True
    assert pred["months_of_history"] == 4
    assert pred["predicted_total_expense"] > 0
    assert pred["confidence_score"] >= 45
    assert len(pred["category_predictions"]) >= 1

    # Verify Dashboard KPIs
    dash = client.get("/api/dashboard", headers=auth_headers(token)).get_json()
    assert dash["kpis"]["total_income"] == 20000.0
    assert dash["kpis"]["total_expenses"] == 10200.0
    assert dash["kpis"]["available_balance"] == 9800.0


def test_goals_recurring_loans_and_calendar(client):
    token, _ = register_and_login(client, email="wealth@spendwise.test")
    today = date.today()

    # Savings Goal + Contribution
    g_res = client.post(
        "/api/goals",
        headers=auth_headers(token),
        json={
            "title": "Emergency Reserve",
            "target_amount": 2000,
            "current_amount": 500,
            "deadline": (today + timedelta(days=180)).isoformat(),
        },
    )
    assert g_res.status_code == 201
    goal_id = g_res.get_json()["goal"]["id"]

    c_res = client.post(
        f"/api/goals/{goal_id}/contribute",
        headers=auth_headers(token),
        json={"amount": 600, "note": "Bonus deposit"},
    )
    assert c_res.status_code == 201
    goal_data = c_res.get_json()["goal"]
    assert goal_data["current_amount"] == 1100.0
    assert goal_data["progress_pct"] == 55.0

    # Recurring Payment + Mark Paid
    rp_res = client.post(
        "/api/recurring",
        headers=auth_headers(token),
        json={
            "title": "Fiber Internet",
            "payment_type": "Internet Bill",
            "category": "Utilities",
            "amount": 75.0,
            "frequency": "monthly",
            "next_due_date": today.isoformat(),
        },
    )
    assert rp_res.status_code == 201
    rp_id = rp_res.get_json()["item"]["id"]

    pay_rp = client.post(f"/api/recurring/{rp_id}/pay", headers=auth_headers(token), json={})
    assert pay_rp.status_code == 200
    assert pay_rp.get_json()["transaction"]["amount"] == 75.0
    assert pay_rp.get_json()["item"]["next_due_date"] > today.isoformat()

    # Loan EMI calculation & repayment split
    emi = calculate_emi(12000, 12.0, 12)
    assert round(emi, 2) == 1066.19
    interest, principal, rem = calculate_payment_split(12000, 12.0, emi)
    assert interest == 120.0
    assert round(principal, 2) == 946.19
    assert round(rem, 2) == 11053.81

    loan_res = client.post(
        "/api/debts",
        headers=auth_headers(token),
        json={
            "name": "Auto Loan",
            "lender": "Credit Union",
            "principal_amount": 12000,
            "interest_rate": 12.0,
            "tenure_months": 12,
            "start_date": today.isoformat(),
        },
    )
    assert loan_res.status_code == 201
    loan = loan_res.get_json()["loan"]
    assert loan["emi_amount"] == 1066.19

    pay_loan = client.post(
        f"/api/debts/{loan['id']}/pay",
        headers=auth_headers(token),
        json={"amount": 1066.19},
    )
    assert pay_loan.status_code == 201
    assert pay_loan.get_json()["loan"]["remaining_balance"] == 11053.81

    # Calendar endpoint includes transactions
    cal_res = client.get(
        f"/api/calendar?month={today.month}&year={today.year}",
        headers=auth_headers(token),
    )
    assert cal_res.status_code == 200
    assert cal_res.get_json()["days_in_month"] >= 28


def test_reports_backup_and_admin_rbac(app, client):
    token_user, user_obj = register_and_login(client, email="regular@spendwise.test")
    today = date.today()

    client.post(
        "/api/transactions",
        headers=auth_headers(token_user),
        json={
            "type": "income",
            "category": "Freelancing",
            "amount": 2500,
            "transaction_date": today.isoformat(),
            "payment_method": "Bank Transfer",
            "description": "Web platform milestone",
        },
    )
    client.post(
        "/api/transactions",
        headers=auth_headers(token_user),
        json={
            "type": "expense",
            "category": "Software",
            "amount": 120,
            "transaction_date": today.isoformat(),
            "payment_method": "Credit Card",
            "description": "Cloud hosting",
        },
    )

    # CSV & PDF exports
    csv_res = client.get("/api/analytics/export/csv", headers=auth_headers(token_user))
    assert csv_res.status_code == 200
    assert b"Freelancing" in csv_res.data

    pdf_res = client.get("/api/analytics/export/pdf", headers=auth_headers(token_user))
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")

    # Backup & Restore
    bak_res = client.get("/api/settings/backup", headers=auth_headers(token_user))
    assert bak_res.status_code == 200
    backup_json = bak_res.get_json()
    assert len(backup_json["transactions"]) == 2

    rst_res = client.post(
        "/api/settings/restore",
        headers=auth_headers(token_user),
        json=backup_json,
    )
    assert rst_res.status_code == 200
    assert rst_res.get_json()["restored_counts"]["transactions"] == 2

    # Regular user blocked from Admin routes (403)
    forbidden = client.get("/api/admin/overview", headers=auth_headers(token_user))
    assert forbidden.status_code == 403

    # Create admin user and verify backend admin access + user suspension
    with app.app_context():
        admin_u = User(full_name="Admin Boss", email="boss@spendwise.test", role="admin", status="active")
        admin_u.set_password("AdminPass123")
        db.session.add(admin_u)
        db.session.commit()

    admin_login = client.post(
        "/api/auth/login",
        json={"email": "boss@spendwise.test", "password": "AdminPass123"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.get_json()["token"]

    admin_ov = client.get("/api/admin/overview", headers=auth_headers(admin_token))
    assert admin_ov.status_code == 200
    assert admin_ov.get_json()["platform_stats"]["total_users"] >= 2

    # Suspend regular user -> their token is immediately rejected
    susp = client.patch(
        f"/api/admin/users/{user_obj['id']}",
        headers=auth_headers(admin_token),
        json={"status": "suspended"},
    )
    assert susp.status_code == 200

    blocked_user = client.get("/api/dashboard", headers=auth_headers(token_user))
    assert blocked_user.status_code == 401
