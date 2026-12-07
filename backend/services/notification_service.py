from datetime import date
from extensions import db
from models.finance import Budget, RecurringPayment, SavingsGoal, Loan
from models.system import Notification
from services.finance_calc import get_month_category_spending


def _create_notification_if_missing(
    user_id: int,
    notif_type: str,
    severity: str,
    title: str,
    message: str,
    reference_key: str,
) -> bool:
    existing = Notification.query.filter_by(user_id=user_id, reference_key=reference_key).first()
    if existing:
        return False
    db.session.add(
        Notification(
            user_id=user_id,
            type=notif_type,
            severity=severity,
            title=title[:140],
            message=message,
            reference_key=reference_key[:120],
            is_read=False,
        )
    )
    return True


def sync_user_notifications(user_id: int) -> int:
    """Evaluate real user DB state and create deduplicated notifications for real alerts."""
    today = date.today()
    created_count = 0

    # 1. Budget threshold alerts (75%, 90%, 100%) for current month
    budgets = Budget.query.filter_by(user_id=user_id, month=today.month, year=today.year).all()
    if budgets:
        spending = get_month_category_spending(user_id, today.month, today.year)
        for b in budgets:
            spent = spending.get(b.category, 0.0)
            if b.limit_amount <= 0:
                continue
            pct = (spent / b.limit_amount) * 100.0
            if pct >= 100.0:
                ref = f"budget:{b.id}:{today.year}-{today.month}:100"
                if _create_notification_if_missing(
                    user_id,
                    "budget_alert",
                    "critical",
                    f"Budget Exceeded: {b.category}",
                    f"You have spent {spent:.2f} out of your {b.limit_amount:.2f} {b.category} budget ({pct:.1f}%).",
                    ref,
                ):
                    b.alert_100_sent = True
                    created_count += 1
            elif pct >= 90.0:
                ref = f"budget:{b.id}:{today.year}-{today.month}:90"
                if _create_notification_if_missing(
                    user_id,
                    "budget_alert",
                    "warning",
                    f"Budget Critical (90%+): {b.category}",
                    f"Your {b.category} spending reached {pct:.1f}% ({spent:.2f} of {b.limit_amount:.2f}).",
                    ref,
                ):
                    b.alert_90_sent = True
                    created_count += 1
            elif pct >= 75.0:
                ref = f"budget:{b.id}:{today.year}-{today.month}:75"
                if _create_notification_if_missing(
                    user_id,
                    "budget_alert",
                    "warning",
                    f"Budget Alert (75%+): {b.category}",
                    f"Your {b.category} spending reached {pct:.1f}% ({spent:.2f} of {b.limit_amount:.2f}).",
                    ref,
                ):
                    b.alert_75_sent = True
                    created_count += 1

    # 2. Upcoming & overdue recurring payments
    recurring_items = RecurringPayment.query.filter_by(user_id=user_id, is_active=True).all()
    for rp in recurring_items:
        days_until = (rp.next_due_date - today).days
        if days_until < 0:
            ref = f"recurring:{rp.id}:{rp.next_due_date.isoformat()}:overdue"
            if _create_notification_if_missing(
                user_id,
                "recurring_due",
                "critical",
                f"Overdue Payment: {rp.title}",
                f"{rp.title} ({rp.amount:.2f}) was due on {rp.next_due_date.isoformat()}.",
                ref,
            ):
                created_count += 1
        elif days_until <= max(1, rp.reminder_days_before):
            ref = f"recurring:{rp.id}:{rp.next_due_date.isoformat()}:upcoming"
            when = "today" if days_until == 0 else f"in {days_until} day(s)"
            if _create_notification_if_missing(
                user_id,
                "recurring_due",
                "info",
                f"Upcoming Payment: {rp.title}",
                f"{rp.title} ({rp.amount:.2f}) is due {when} ({rp.next_due_date.isoformat()}).",
                ref,
            ):
                created_count += 1

    # 3. Loan EMI due dates
    loans = Loan.query.filter_by(user_id=user_id, status="active").all()
    for loan in loans:
        if loan.next_due_date:
            days_until = (loan.next_due_date - today).days
            if days_until < 0:
                ref = f"loan:{loan.id}:{loan.next_due_date.isoformat()}:overdue"
                if _create_notification_if_missing(
                    user_id,
                    "loan_due",
                    "critical",
                    f"EMI Overdue: {loan.name}",
                    f"EMI of {loan.emi_amount:.2f} for {loan.name} was due on {loan.next_due_date.isoformat()}.",
                    ref,
                ):
                    created_count += 1
            elif days_until <= 5:
                ref = f"loan:{loan.id}:{loan.next_due_date.isoformat()}:due"
                when = "today" if days_until == 0 else f"in {days_until} day(s)"
                if _create_notification_if_missing(
                    user_id,
                    "loan_due",
                    "warning",
                    f"Loan EMI Due: {loan.name}",
                    f"EMI of {loan.emi_amount:.2f} for {loan.name} is due {when} ({loan.next_due_date.isoformat()}).",
                    ref,
                ):
                    created_count += 1

    # 4. Savings goal milestones (50%, 75%, 100%)
    goals = SavingsGoal.query.filter_by(user_id=user_id).all()
    for goal in goals:
        if goal.target_amount <= 0:
            continue
        pct = (goal.current_amount / goal.target_amount) * 100.0
        for milestone in (100, 75, 50):
            if pct >= milestone:
                ref = f"goal:{goal.id}:milestone:{milestone}"
                title = f"Goal Achieved: {goal.title}" if milestone == 100 else f"Savings Milestone ({milestone}%): {goal.title}"
                msg = (
                    f"Congratulations! You reached 100% of your '{goal.title}' goal ({goal.current_amount:.2f} / {goal.target_amount:.2f})."
                    if milestone == 100
                    else f"You have saved {pct:.1f}% toward '{goal.title}' ({goal.current_amount:.2f} / {goal.target_amount:.2f})."
                )
                if _create_notification_if_missing(
                    user_id,
                    "savings_milestone",
                    "success",
                    title,
                    msg,
                    ref,
                ):
                    created_count += 1
                break

    if created_count > 0:
        db.session.commit()
    return created_count
