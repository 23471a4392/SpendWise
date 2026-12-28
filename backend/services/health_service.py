from datetime import date
from sqlalchemy import extract, func
from extensions import db
from models.finance import Budget, Loan, SavingsGoal, Transaction
from services.finance_calc import get_month_category_spending


def compute_financial_health_score(user_id: int) -> dict:
    """Compute a transparent 0-100 Financial Health Score from real DB ledgers."""
    today = date.today()

    total_income = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == user_id, Transaction.type == "income")
        .scalar()
    )
    total_expense = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == user_id, Transaction.type == "expense")
        .scalar()
    )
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
    month_expense = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            extract("month", Transaction.transaction_date) == today.month,
            extract("year", Transaction.transaction_date) == today.year,
        )
        .scalar()
    )

    savings_goals_total = sum(
        float(g.current_amount) for g in SavingsGoal.query.filter_by(user_id=user_id).all()
    )
    cash_balance = max(0.0, total_income - total_expense)
    liquid_reserves = round(cash_balance + savings_goals_total, 2)

    # 1. Savings Rate Pillar (0 - 30 pts): 20%+ savings rate earns full 30 pts
    if total_income > 0:
        savings_rate = ((total_income - total_expense) / total_income) * 100.0
        savings_pts = round(max(0.0, min(30.0, (savings_rate / 20.0) * 30.0)), 1)
    else:
        savings_rate = 0.0
        savings_pts = 0.0

    # 2. Budget Discipline Pillar (0 - 25 pts)
    budgets = Budget.query.filter_by(user_id=user_id, month=today.month, year=today.year).all()
    if budgets:
        spending = get_month_category_spending(user_id, today.month, today.year)
        total_limit = sum(float(b.limit_amount) for b in budgets)
        total_budget_spent = sum(spending.get(b.category, 0.0) for b in budgets)
        util_pct = (total_budget_spent / total_limit) * 100.0 if total_limit > 0 else 0.0
        if util_pct <= 85.0:
            budget_pts = 25.0
        elif util_pct <= 100.0:
            budget_pts = round(25.0 - ((util_pct - 85.0) / 15.0) * 8.0, 1)
        else:
            budget_pts = round(max(0.0, 17.0 - ((util_pct - 100.0) / 50.0) * 17.0), 1)
    else:
        util_pct = None
        budget_pts = 12.5  # Neutral baseline when no budgets are configured

    # 3. Emergency Runway Pillar (0 - 25 pts): 6+ months of reserves earns full 25 pts
    monthly_burn = month_expense if month_expense > 0 else (total_expense / 3.0 if total_expense > 0 else 0.0)
    if monthly_burn > 0:
        runway_months = round(liquid_reserves / monthly_burn, 1)
        runway_pts = round(max(0.0, min(25.0, (runway_months / 6.0) * 25.0)), 1)
    else:
        runway_months = 0.0 if liquid_reserves == 0 else 12.0
        runway_pts = 25.0 if liquid_reserves > 0 else 0.0

    # 4. Debt-to-Income Pillar (0 - 20 pts): EMI <= 15% of monthly income earns full 20 pts
    active_loans = Loan.query.filter_by(user_id=user_id, status="active").all()
    monthly_emi = sum(float(l.emi_amount) for l in active_loans)
    ref_income = month_income if month_income > 0 else (total_income / 3.0 if total_income > 0 else 0.0)
    if monthly_emi == 0:
        dti_pct = 0.0
        debt_pts = 20.0
    elif ref_income > 0:
        dti_pct = round((monthly_emi / ref_income) * 100.0, 1)
        if dti_pct <= 15.0:
            debt_pts = 20.0
        elif dti_pct >= 50.0:
            debt_pts = 0.0
        else:
            debt_pts = round(20.0 * (1.0 - (dti_pct - 15.0) / 35.0), 1)
    else:
        dti_pct = 100.0
        debt_pts = 0.0

    total_score = round(savings_pts + budget_pts + runway_pts + debt_pts, 1)
    grade = (
        "Excellent" if total_score >= 80
        else "Good" if total_score >= 65
        else "Fair" if total_score >= 45
        else "Needs Attention"
    )

    recommendations = []
    if savings_rate < 15.0:
        recommendations.append("Target a 15–20% net savings rate by trimming top discretionary expense categories.")
    if runway_months < 3.0:
        recommendations.append("Build your Emergency Reserve toward 3–6 months of essential monthly expenses.")
    if util_pct is None:
        recommendations.append("Set monthly category budgets in the Smart Budget Planner for tighter spending control.")
    elif util_pct > 90.0:
        recommendations.append("Current monthly budget utilization exceeds 90%; review variable spending.")
    if dti_pct > 30.0:
        recommendations.append("Monthly EMI obligations exceed 30% of income; prioritize high-interest debt paydown.")

    return {
        "score": total_score,
        "grade": grade,
        "metrics": {
            "savings_rate_pct": round(savings_rate, 1),
            "budget_utilization_pct": round(util_pct, 1) if util_pct is not None else None,
            "emergency_runway_months": runway_months,
            "liquid_reserves": liquid_reserves,
            "monthly_burn_rate": round(monthly_burn, 2),
            "debt_to_income_pct": dti_pct,
        },
        "pillars": [
            {"name": "Savings Rate", "score": savings_pts, "max_score": 30},
            {"name": "Budget Discipline", "score": budget_pts, "max_score": 25},
            {"name": "Emergency Runway", "score": runway_pts, "max_score": 25},
            {"name": "Debt-to-Income", "score": debt_pts, "max_score": 20},
        ],
        "recommendations": recommendations,
    }
