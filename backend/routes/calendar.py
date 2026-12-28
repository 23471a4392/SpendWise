from collections import defaultdict
from datetime import date
import calendar
from flask import Blueprint, Response, g, jsonify, request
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


@calendar_bp.get("/export.ics")
@login_required
def export_calendar_ics():
    user = g.current_user
    recurring = RecurringPayment.query.filter_by(user_id=user.id, is_active=True).all()
    loans = Loan.query.filter(
        Loan.user_id == user.id,
        Loan.status == "active",
        Loan.next_due_date.isnot(None),
    ).all()
    goals = SavingsGoal.query.filter(
        SavingsGoal.user_id == user.id,
        SavingsGoal.status == "active",
        SavingsGoal.deadline.isnot(None),
    ).all()

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SpendWise//Financial Calendar//EN",
        "CALSCALE:GREGORIAN",
    ]

    def _add_event(uid: str, dt: date, summary: str, desc: str):
        dt_str = dt.strftime("%Y%m%d")
        safe_summary = summary.replace("\n", " ").replace(",", "\\,")
        safe_desc = desc.replace("\n", " ").replace(",", "\\,")
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}@spendwise.local",
            f"DTSTART;VALUE=DATE:{dt_str}",
            f"SUMMARY:{safe_summary}",
            f"DESCRIPTION:{safe_desc}",
            "END:VEVENT",
        ])

    for rp in recurring:
        if rp.next_due_date:
            _add_event(
                f"rp-{rp.id}",
                rp.next_due_date,
                f"Bill Due: {rp.title} ({user.currency} {float(rp.amount):.2f})",
                f"Recurring {rp.frequency} payment in {rp.category}",
            )

    for loan in loans:
        _add_event(
            f"loan-{loan.id}",
            loan.next_due_date,
            f"Loan EMI: {loan.name} ({user.currency} {float(loan.emi_amount):.2f})",
            f"Remaining balance: {float(loan.remaining_balance):.2f}",
        )

    for goal in goals:
        _add_event(
            f"goal-{goal.id}",
            goal.deadline,
            f"Goal Deadline: {goal.title}",
            f"Target: {float(goal.target_amount):.2f}, Saved: {float(goal.current_amount):.2f}",
        )

    lines.append("END:VCALENDAR")
    ics_payload = "\r\n".join(lines) + "\r\n"
    return Response(
        ics_payload,
        mimetype="text/calendar",
        headers={"Content-Disposition": "attachment; filename=spendwise_financial_calendar.ics"},
    )
