from collections import defaultdict
from datetime import date, timedelta
import calendar
from flask import Blueprint, g, jsonify, request
from sqlalchemy import extract
from models.finance import Loan, RecurringPayment, SavingsGoal, Transaction
from utils.auth_decorators import login_required

calendar_bp = Blueprint("calendar", __name__, url_prefix="/api/calendar")


@calendar_bp.get("")
@login_required
def get_calendar_month():
    today = date.today()
    try:
        month = int(request.args.get("month", today.month))
        year = int(request.args.get("year", today.year))
        if not (1 <= month <= 12) or not (2000 <= year <= 2100):
            return jsonify({"error": "Invalid month or year."}), 400
    except ValueError:
        return jsonify({"error": "Invalid month or year."}), 400

    days_in_month = calendar.monthrange(year, month)[1]
    first_weekday = date(year, month, 1).weekday()  # 0=Mon .. 6=Sun

    txs = (
        Transaction.query.filter(
            Transaction.user_id == g.current_user.id,
            extract("month", Transaction.transaction_date) == month,
            extract("year", Transaction.transaction_date) == year,
        )
        .order_by(Transaction.transaction_date.asc(), Transaction.id.asc())
        .all()
    )

    recurring = RecurringPayment.query.filter(
        RecurringPayment.user_id == g.current_user.id,
        RecurringPayment.is_active.is_(True),
        extract("month", RecurringPayment.next_due_date) == month,
        extract("year", RecurringPayment.next_due_date) == year,
    ).all()

    loans = Loan.query.filter(
        Loan.user_id == g.current_user.id,
        Loan.status == "active",
        Loan.next_due_date.isnot(None),
        extract("month", Loan.next_due_date) == month,
        extract("year", Loan.next_due_date) == year,
    ).all()

    day_map = defaultdict(lambda: {"income": 0.0, "expense": 0.0, "transactions": [], "upcoming_payments": []})

    for tx in txs:
        key = tx.transaction_date.isoformat()
        day_map[key][tx.type] += float(tx.amount)
        day_map[key]["transactions"].append(tx.to_dict())

    for rp in recurring:
        key = rp.next_due_date.isoformat()
        day_map[key]["upcoming_payments"].append({
            "id": f"rp-{rp.id}",
            "kind": "recurring",
            "title": rp.title,
            "category": rp.category,
            "amount": round(float(rp.amount), 2),
            "due_date": key,
        })

    for loan in loans:
        key = loan.next_due_date.isoformat()
        day_map[key]["upcoming_payments"].append({
            "id": f"loan-{loan.id}",
            "kind": "loan_emi",
            "title": f"{loan.name} EMI",
            "category": "Debt & EMI",
            "amount": round(float(loan.emi_amount), 2),
            "due_date": key,
        })

    days = []
    for d in range(1, days_in_month + 1):
        iso = date(year, month, d).isoformat()
        info = day_map[iso]
        days.append({
            "date": iso,
            "day": d,
            "income": round(info["income"], 2),
            "expense": round(info["expense"], 2),
            "transactions": info["transactions"],
            "upcoming_payments": info["upcoming_payments"],
        })

    return jsonify({
        "month": month,
        "year": year,
        "days_in_month": days_in_month,
        "first_weekday": first_weekday,
        "days": days,
    }), 200


@calendar_bp.get("/agenda")
@login_required
def get_upcoming_agenda():
    try:
        days = int(request.args.get("days", "7"))
    except ValueError:
        return jsonify({"error": "days must be an integer."}), 400
    if days < 1 or days > 90:
        return jsonify({"error": "days must be between 1 and 90."}), 400

    today = date.today()
    horizon = today + timedelta(days=days)
    user_id = g.current_user.id

    events = []
    for rp in RecurringPayment.query.filter_by(user_id=user_id, is_active=True).all():
        if rp.next_due_date and today <= rp.next_due_date <= horizon:
            events.append({
                "kind": "recurring_bill",
                "title": rp.title,
                "amount": round(float(rp.amount), 2),
                "date": rp.next_due_date.isoformat(),
                "days_until": (rp.next_due_date - today).days,
            })

    for loan in Loan.query.filter(Loan.user_id == user_id, Loan.status == "active", Loan.next_due_date.isnot(None)).all():
        if today <= loan.next_due_date <= horizon:
            events.append({
                "kind": "loan_emi",
                "title": f"{loan.name} EMI",
                "amount": round(float(loan.emi_amount), 2),
                "date": loan.next_due_date.isoformat(),
                "days_until": (loan.next_due_date - today).days,
            })

    for goal in SavingsGoal.query.filter(SavingsGoal.user_id == user_id, SavingsGoal.status == "active", SavingsGoal.deadline.isnot(None)).all():
        if today <= goal.deadline <= horizon:
            events.append({
                "kind": "goal_deadline",
                "title": goal.title,
                "amount": round(max(0.0, float(goal.target_amount) - float(goal.current_amount)), 2),
                "date": goal.deadline.isoformat(),
                "days_until": (goal.deadline - today).days,
            })

    events.sort(key=lambda e: e["date"])
    return jsonify({
        "window_days": days,
        "event_count": len(events),
        "events": events,
    }), 200
