import calendar
from datetime import date, timedelta
from sqlalchemy import extract, func
from extensions import db
from models.finance import Transaction, Budget, SavingsGoal, GoalContribution


def add_months(source_date: date, months: int) -> date:
    month = source_date.month - 1 + months
    year = source_date.year + month // 12
    month = month % 12 + 1
    day = min(source_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def advance_due_date(current_due: date, frequency: str) -> date:
    if frequency == "weekly":
        return current_due + timedelta(days=7)
    if frequency == "quarterly":
        return add_months(current_due, 3)
    if frequency == "yearly":
        return add_months(current_due, 12)
    return add_months(current_due, 1)


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    if principal <= 0 or tenure_months <= 0:
        return 0.0
    if annual_rate <= 0:
        return round(principal / tenure_months, 2)
    monthly_rate = annual_rate / (12.0 * 100.0)
    factor = (1 + monthly_rate) ** tenure_months
    emi = principal * monthly_rate * factor / (factor - 1)
    return round(emi, 2)


def calculate_payment_split(remaining_balance: float, annual_rate: float, payment_amount: float) -> tuple[float, float, float]:
    """Return (interest_component, principal_component, new_remaining_balance)."""
    if remaining_balance <= 0:
        return 0.0, 0.0, 0.0
    monthly_rate = max(0.0, annual_rate) / (12.0 * 100.0)
    interest = round(remaining_balance * monthly_rate, 2)
    if payment_amount >= remaining_balance + interest:
        principal_paid = round(remaining_balance, 2)
        interest_paid = round(interest, 2)
        new_balance = 0.0
        return interest_paid, principal_paid, new_balance

    if payment_amount <= interest:
        # Payment covers only part of interest; principal does not drop
        return round(payment_amount, 2), 0.0, round(remaining_balance, 2)

    principal_paid = round(payment_amount - interest, 2)
    new_balance = round(max(0.0, remaining_balance - principal_paid), 2)
    return interest, principal_paid, new_balance


def estimate_goal_completion(goal: SavingsGoal) -> dict:
    remaining = max(0.0, float(goal.target_amount) - float(goal.current_amount))
    if remaining <= 0:
        return {
            "estimated_completion_date": date.today().isoformat(),
            "monthly_pace": 0.0,
            "months_needed": 0,
            "on_track": True,
            "note": "Goal target achieved.",
        }

    contributions = GoalContribution.query.filter_by(goal_id=goal.id).order_by(GoalContribution.contribution_date.asc()).all()
    if not contributions:
        if goal.deadline:
            days_left = max(1, (goal.deadline - date.today()).days)
            months_left = max(1.0, days_left / 30.44)
            needed_per_month = round(remaining / months_left, 2)
            return {
                "estimated_completion_date": None,
                "monthly_pace": 0.0,
                "months_needed": None,
                "required_monthly_pace": needed_per_month,
                "on_track": None,
                "note": f"Add contributions to project completion. Need ~{needed_per_month:.2f}/mo to meet deadline.",
            }
        return {
            "estimated_completion_date": None,
            "monthly_pace": 0.0,
            "months_needed": None,
            "required_monthly_pace": None,
            "on_track": None,
            "note": "No contributions recorded yet.",
        }

    first_date = contributions[0].contribution_date
    total_contributed = sum(float(c.amount) for c in contributions)
    span_days = max(30, (date.today() - first_date).days + 1)
    monthly_pace = round(total_contributed / (span_days / 30.44), 2)
    if monthly_pace <= 0:
        return {
            "estimated_completion_date": None,
            "monthly_pace": 0.0,
            "months_needed": None,
            "on_track": False,
            "note": "Insufficient positive contribution velocity.",
        }

    months_needed = remaining / monthly_pace
    est_days = int(round(months_needed * 30.44))
    est_date = date.today() + timedelta(days=est_days)

    on_track = True
    required_monthly = None
    if goal.deadline:
        days_left = (goal.deadline - date.today()).days
        if days_left > 0:
            required_monthly = round(remaining / max(0.5, days_left / 30.44), 2)
        on_track = est_date <= goal.deadline

    return {
        "estimated_completion_date": est_date.isoformat(),
        "monthly_pace": monthly_pace,
        "months_needed": round(months_needed, 1),
        "required_monthly_pace": required_monthly,
        "on_track": on_track,
        "note": "On track for deadline." if on_track else "Increase monthly contributions to meet deadline.",
    }


def get_month_category_spending(user_id: int, month: int, year: int) -> dict[str, float]:
    rows = (
        db.session.query(Transaction.category, func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            extract("month", Transaction.transaction_date) == month,
            extract("year", Transaction.transaction_date) == year,
        )
        .group_by(Transaction.category)
        .all()
    )
    return {cat: round(float(total), 2) for cat, total in rows}
