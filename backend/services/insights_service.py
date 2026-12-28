from collections import defaultdict
from datetime import date
from models.finance import Budget, RecurringPayment, SavingsGoal, Transaction
from services.finance_calc import get_month_category_spending


def generate_financial_insights(user_id: int) -> dict:
    """Generate deterministic, data-grounded financial insights from real DB records."""
    today = date.today()
    txs = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.transaction_date.desc()).all()

    if not txs:
        return {
            "insight_count": 0,
            "insights": [
                {
                    "id": "empty-ledger",
                    "category": "Onboarding",
                    "severity": "info",
                    "title": "Record Transactions to Unlock Personalized Insights",
                    "detail": "Add income and expense entries to generate weekend spending ratios, category concentration alerts, and savings velocity insights.",
                    "metric": "0 entries",
                }
            ],
        }

    expenses = [t for t in txs if t.type == "expense"]
    incomes = [t for t in txs if t.type == "income"]
    total_income = sum(float(t.amount) for t in incomes)
    total_expense = sum(float(t.amount) for t in expenses)

    insights = []

    # 1. Cashflow balance insight
    if total_income > 0:
        savings_rate = round(((total_income - total_expense) / total_income) * 100, 1)
        if savings_rate >= 20:
            insights.append({
                "id": "strong-savings-rate",
                "category": "Cashflow",
                "severity": "success",
                "title": "Strong Net Savings Rate",
                "detail": f"You are retaining {savings_rate}% of your recorded income ({total_income - total_expense:,.2f} net surplus).",
                "metric": f"{savings_rate}% saved",
            })
        elif savings_rate < 5:
            insights.append({
                "id": "tight-cashflow",
                "category": "Cashflow",
                "severity": "warning",
                "title": "Thin Cashflow Margin",
                "detail": f"Expenses consume {round(100 - savings_rate, 1)}% of your recorded income. Review top variable categories to widen your buffer.",
                "metric": f"{savings_rate}% saved",
            })

    # 2. Top expense category concentration
    cat_totals = defaultdict(float)
    for t in expenses:
        cat_totals[t.category] += float(t.amount)
    if cat_totals and total_expense > 0:
        top_cat, top_val = max(cat_totals.items(), key=lambda x: x[1])
        share = round((top_val / total_expense) * 100, 1)
        if share >= 35:
            insights.append({
                "id": "category-concentration",
                "category": "Spending",
                "severity": "warning",
                "title": f"High Concentration in {top_cat}",
                "detail": f"{top_cat} accounts for {share}% ({top_val:,.2f}) of all recorded expenses.",
                "metric": f"{share}% share",
            })

    # 3. Weekend vs weekday spend comparison
    wd = [float(t.amount) for t in expenses if t.transaction_date.weekday() < 5]
    we = [float(t.amount) for t in expenses if t.transaction_date.weekday() >= 5]
    if wd and we:
        wd_avg = sum(wd) / len(wd)
        we_avg = sum(we) / len(we)
        if we_avg > wd_avg * 1.25:
            diff_pct = round(((we_avg / max(wd_avg, 1)) - 1) * 100, 1)
            insights.append({
                "id": "weekend-spike",
                "category": "Habits",
                "severity": "info",
                "title": "Elevated Weekend Ticket Size",
                "detail": f"Your average weekend expense ({we_avg:,.2f}) is {diff_pct}% higher than weekday transactions ({wd_avg:,.2f}).",
                "metric": f"+{diff_pct}% weekend",
            })

    # 4. Current month budget headroom
    budgets = Budget.query.filter_by(user_id=user_id, month=today.month, year=today.year).all()
    if budgets:
        spending = get_month_category_spending(user_id, today.month, today.year)
        over = [b for b in budgets if spending.get(b.category, 0.0) > b.limit_amount]
        if over:
            insights.append({
                "id": "budget-overruns",
                "category": "Budgets",
                "severity": "critical",
                "title": f"{len(over)} Category Budget(s) Exceeded",
                "detail": f"Exceeded limits in: {', '.join(b.category for b in over)}.",
                "metric": f"{len(over)} over limit",
            })
        else:
            insights.append({
                "id": "budgets-on-track",
                "category": "Budgets",
                "severity": "success",
                "title": "All Monthly Budgets Within Limit",
                "detail": f"All {len(budgets)} configured category budgets are currently within their monthly caps.",
                "metric": f"{len(budgets)} on track",
            })

    # 5. Recurring commitments ratio
    active_recurring = RecurringPayment.query.filter_by(user_id=user_id, is_active=True, frequency="monthly").all()
    if active_recurring:
        rec_total = sum(float(r.amount) for r in active_recurring)
        insights.append({
            "id": "fixed-commitments",
            "category": "Commitments",
            "severity": "info",
            "title": "Monthly Fixed Commitments",
            "detail": f"You have {len(active_recurring)} active monthly recurring bills totaling {rec_total:,.2f}/mo.",
            "metric": f"{rec_total:,.2f}/mo",
        })

    # 6. Savings goals progress
    active_goals = SavingsGoal.query.filter_by(user_id=user_id, status="active").all()
    if active_goals:
        avg_pct = round(
            sum(min(100.0, (float(g.current_amount) / max(1.0, float(g.target_amount))) * 100.0) for g in active_goals)
            / len(active_goals),
            1,
        )
        insights.append({
            "id": "goal-momentum",
            "category": "Goals",
            "severity": "success" if avg_pct >= 50 else "info",
            "title": "Savings Goal Momentum",
            "detail": f"Across {len(active_goals)} active goal(s), average completion is {avg_pct}%.",
            "metric": f"{avg_pct}% avg",
        })

    return {
        "insight_count": len(insights),
        "insights": insights,
    }
