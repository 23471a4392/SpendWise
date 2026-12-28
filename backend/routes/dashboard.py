from collections import defaultdict
from datetime import date, timedelta
from flask import Blueprint, g, jsonify
from sqlalchemy import extract, func
from extensions import db
from models.finance import Budget, Loan, RecurringPayment, SavingsGoal, Transaction
from services.finance_calc import add_months, get_month_category_spending
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("")
@login_required
def get_dashboard():
    user_id = g.current_user.id
    today = date.today()
    sync_user_notifications(user_id)

    # All-time totals
    total_income = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == user_id, Transaction.type == "income")
        .scalar()
    )
    total_expenses = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == user_id, Transaction.type == "expense")
        .scalar()
    )
    available_balance = round(total_income - total_expenses, 2)

    # Total savings across savings goals
    goals = SavingsGoal.query.filter_by(user_id=user_id).order_by(SavingsGoal.created_at.desc()).all()
    total_savings = round(sum(float(goal.current_amount) for goal in goals), 2)

    # Current month totals
    month_income = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "income",
            extract("month", Transaction.transaction_date) == today.month,
            extract("year", Transaction.transaction_date) == today.year,
        )
        .scalar()
    )
    month_expenses = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            extract("month", Transaction.transaction_date) == today.month,
            extract("year", Transaction.transaction_date) == today.year,
        )
        .scalar()
    )

    # Monthly budget utilization
    budgets = Budget.query.filter_by(user_id=user_id, month=today.month, year=today.year).all()
    cat_spending = get_month_category_spending(user_id, today.month, today.year)
    total_budget_limit = round(sum(float(b.limit_amount) for b in budgets), 2)
    total_budget_spent = round(sum(cat_spending.get(b.category, 0.0) for b in budgets), 2)
    budget_utilization_pct = (
        round((total_budget_spent / total_budget_limit) * 100, 1) if total_budget_limit > 0 else 0.0
    )

    # Expense category breakdown (current month, fallback to all-time if current month empty)
    if cat_spending:
        expense_breakdown = [
            {"category": k, "amount": round(v, 2)}
            for k, v in sorted(cat_spending.items(), key=lambda x: x[1], reverse=True)
        ]
        breakdown_scope = f"{today.strftime('%B %Y')}"
    else:
        all_cat_rows = (
            db.session.query(Transaction.category, func.coalesce(func.sum(Transaction.amount), 0.0))
            .filter(Transaction.user_id == user_id, Transaction.type == "expense")
            .group_by(Transaction.category)
            .all()
        )
        expense_breakdown = [
            {"category": cat, "amount": round(float(val), 2)}
            for cat, val in sorted(all_cat_rows, key=lambda x: x[1], reverse=True)
        ]
        breakdown_scope = "All Time"

    # Last 6 months financial trends (income vs expense & net savings)
    six_months_ago = add_months(today.replace(day=1), -5)
    trend_txs = (
        Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= six_months_ago,
        )
        .order_by(Transaction.transaction_date.asc())
        .all()
    )
    monthly_buckets = {}
    for i in range(6):
        m_date = add_months(six_months_ago, i)
        ym = m_date.strftime("%Y-%m")
        monthly_buckets[ym] = {
            "month": ym,
            "label": m_date.strftime("%b %Y"),
            "income": 0.0,
            "expense": 0.0,
            "savings": 0.0,
        }
    for tx in trend_txs:
        ym = tx.transaction_date.strftime("%Y-%m")
        if ym in monthly_buckets:
            monthly_buckets[ym][tx.type] += float(tx.amount)

    monthly_trends = []
    for ym in sorted(monthly_buckets.keys()):
        b = monthly_buckets[ym]
        inc = round(b["income"], 2)
        exp = round(b["expense"], 2)
        monthly_trends.append({
            "month": b["month"],
            "label": b["label"],
            "income": inc,
            "expense": exp,
            "savings": round(inc - exp, 2),
        })

    # Recent transactions
    recent_txs = (
        Transaction.query.filter_by(user_id=user_id)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(6)
        .all()
    )

    # Upcoming payments (recurring + active loan EMIs within 30 days or overdue)
    cutoff = today + timedelta(days=30)
    upcoming_payments = []
    for rp in RecurringPayment.query.filter_by(user_id=user_id, is_active=True).all():
        if rp.next_due_date <= cutoff:
            upcoming_payments.append({
                "id": f"rp-{rp.id}",
                "source_id": rp.id,
                "kind": "recurring",
                "title": rp.title,
                "category": rp.category,
                "amount": round(float(rp.amount), 2),
                "due_date": rp.next_due_date.isoformat(),
                "days_until": (rp.next_due_date - today).days,
            })
    for loan in Loan.query.filter_by(user_id=user_id, status="active").all():
        if loan.next_due_date and loan.next_due_date <= cutoff:
            upcoming_payments.append({
                "id": f"loan-{loan.id}",
                "source_id": loan.id,
                "kind": "loan_emi",
                "title": f"{loan.name} EMI",
                "category": "Debt & EMI",
                "amount": round(float(loan.emi_amount), 2),
                "due_date": loan.next_due_date.isoformat(),
                "days_until": (loan.next_due_date - today).days,
            })
    upcoming_payments.sort(key=lambda p: p["due_date"])

    return jsonify({
        "kpis": {
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expenses, 2),
            "available_balance": available_balance,
            "total_savings": total_savings,
            "month_income": round(month_income, 2),
            "month_expenses": round(month_expenses, 2),
            "monthly_budget_limit": total_budget_limit,
            "monthly_budget_spent": total_budget_spent,
            "monthly_budget_utilization_pct": budget_utilization_pct,
        },
        "recent_transactions": [t.to_dict() for t in recent_txs],
        "monthly_trends": monthly_trends,
        "expense_breakdown": expense_breakdown,
        "expense_breakdown_scope": breakdown_scope,
        "upcoming_payments": upcoming_payments[:8],
        "savings_goals": [goal.to_dict() for goal in goals[:5]],
    }), 200


@dashboard_bp.get("/net-worth")
@login_required
def get_dashboard_net_worth_snapshot():
    from models.investment import InvestmentHolding

    uid = g.current_user.id
    inc = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == uid, Transaction.type == "income")
        .scalar()
    )
    exp = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == uid, Transaction.type == "expense")
        .scalar()
    )
    cash_balance = round(inc - exp, 2)
    savings_total = round(sum(float(s.current_amount) for s in SavingsGoal.query.filter_by(user_id=uid).all()), 2)
    investments_total = round(
        sum(float(h.quantity) * float(h.current_price) for h in InvestmentHolding.query.filter_by(user_id=uid).all()), 2
    )
    debt_total = round(sum(float(l.remaining_balance) for l in Loan.query.filter_by(user_id=uid, status="active").all()), 2)
    total_assets = round(max(0.0, cash_balance) + savings_total + investments_total, 2)
    net_worth = round(cash_balance + savings_total + investments_total - debt_total, 2)

    return jsonify({
        "cash_balance": cash_balance,
        "savings_total": savings_total,
        "investments_total": investments_total,
        "total_assets": total_assets,
        "total_liabilities": debt_total,
        "net_worth": net_worth,
    }), 200
