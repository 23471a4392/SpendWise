from datetime import date, timedelta
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import RecurringPayment, Transaction
from services.finance_calc import advance_due_date
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required
from utils.validators import RECURRING_FREQUENCIES, RECURRING_TYPES, parse_iso_date, parse_positive_amount

recurring_bp = Blueprint("recurring", __name__, url_prefix="/api/recurring")


def _serialize_recurring(rp: RecurringPayment) -> dict:
    today = date.today()
    days_until = (rp.next_due_date - today).days if rp.next_due_date else 0
    due_status = "inactive"
    if rp.is_active:
        if days_until < 0:
            due_status = "overdue"
        elif days_until <= rp.reminder_days_before:
            due_status = "due_soon"
        else:
            due_status = "scheduled"
    data = rp.to_dict()
    data["days_until_due"] = days_until
    data["due_status"] = due_status
    return data


@recurring_bp.get("")
@login_required
def list_recurring():
    items = (
        RecurringPayment.query.filter_by(user_id=g.current_user.id)
        .order_by(RecurringPayment.is_active.desc(), RecurringPayment.next_due_date.asc())
        .all()
    )
    serialized = [_serialize_recurring(rp) for rp in items]
    monthly_commitment = 0.0
    for rp in items:
        if not rp.is_active:
            continue
        amt = float(rp.amount)
        if rp.frequency == "weekly":
            monthly_commitment += amt * 4.33
        elif rp.frequency == "quarterly":
            monthly_commitment += amt / 3.0
        elif rp.frequency == "yearly":
            monthly_commitment += amt / 12.0
        else:
            monthly_commitment += amt

    return jsonify({
        "items": serialized,
        "summary": {
            "active_count": sum(1 for rp in items if rp.is_active),
            "overdue_count": sum(1 for i in serialized if i["due_status"] == "overdue"),
            "due_soon_count": sum(1 for i in serialized if i["due_status"] == "due_soon"),
            "estimated_monthly_total": round(monthly_commitment, 2),
        },
    }), 200


@recurring_bp.post("")
@login_required
def create_recurring():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 120:
        return jsonify({"error": "Title is required (max 120 characters)."}), 400

    payment_type = str(data.get("payment_type", "Custom")).strip()
    if payment_type not in RECURRING_TYPES:
        payment_type = "Custom"

    category = str(data.get("category", "Utilities")).strip()[:80] or "Utilities"
    ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    frequency = str(data.get("frequency", "monthly")).strip().lower()
    if frequency not in RECURRING_FREQUENCIES:
        return jsonify({"error": "Frequency must be weekly, monthly, quarterly, or yearly."}), 400

    ok_date, date_or_err = parse_iso_date(data.get("next_due_date"), "Next due date")
    if not ok_date:
        return jsonify({"error": date_or_err}), 400

    try:
        reminder_days = max(0, min(30, int(data.get("reminder_days_before", 3))))
    except (TypeError, ValueError):
        reminder_days = 3

    rp = RecurringPayment(
        user_id=g.current_user.id,
        title=title,
        payment_type=payment_type,
        category=category,
        amount=amt_or_err,
        frequency=frequency,
        next_due_date=date_or_err,
        payment_method=str(data.get("payment_method", "Bank Transfer")).strip()[:50] or "Bank Transfer",
        reminder_days_before=reminder_days,
        is_active=bool(data.get("is_active", True)),
        notes=str(data.get("notes", "")).strip()[:255],
    )
    db.session.add(rp)
    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"item": _serialize_recurring(rp)}), 201


@recurring_bp.put("/<int:rp_id>")
@login_required
def update_recurring(rp_id: int):
    rp = RecurringPayment.query.filter_by(id=rp_id, user_id=g.current_user.id).first()
    if not rp:
        return jsonify({"error": "Recurring payment not found."}), 404

    data = request.get_json(silent=True) or {}
    if "title" in data:
        title = str(data.get("title", "")).strip()
        if not title or len(title) > 120:
            return jsonify({"error": "Title is required (max 120 characters)."}), 400
        rp.title = title

    if "payment_type" in data:
        pt = str(data.get("payment_type", "")).strip()
        rp.payment_type = pt if pt in RECURRING_TYPES else "Custom"

    if "category" in data and str(data["category"]).strip():
        rp.category = str(data["category"]).strip()[:80]

    if "amount" in data:
        ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Amount")
        if not ok_amt:
            return jsonify({"error": amt_or_err}), 400
        rp.amount = amt_or_err

    if "frequency" in data:
        freq = str(data.get("frequency", "")).strip().lower()
        if freq not in RECURRING_FREQUENCIES:
            return jsonify({"error": "Invalid frequency."}), 400
        rp.frequency = freq

    if "next_due_date" in data:
        ok_d, d_err = parse_iso_date(data.get("next_due_date"), "Next due date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        rp.next_due_date = d_err

    if "payment_method" in data and str(data["payment_method"]).strip():
        rp.payment_method = str(data["payment_method"]).strip()[:50]

    if "reminder_days_before" in data:
        try:
            rp.reminder_days_before = max(0, min(30, int(data["reminder_days_before"])))
        except (TypeError, ValueError):
            pass

    if "is_active" in data:
        rp.is_active = bool(data["is_active"])
    if "notes" in data:
        rp.notes = str(data["notes"]).strip()[:255]

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"item": _serialize_recurring(rp)}), 200


@recurring_bp.delete("/<int:rp_id>")
@login_required
def delete_recurring(rp_id: int):
    rp = RecurringPayment.query.filter_by(id=rp_id, user_id=g.current_user.id).first()
    if not rp:
        return jsonify({"error": "Recurring payment not found."}), 404
    db.session.delete(rp)
    db.session.commit()
    return jsonify({"message": "Recurring payment deleted."}), 200


@recurring_bp.post("/<int:rp_id>/pay")
@login_required
def mark_recurring_paid(rp_id: int):
    rp = RecurringPayment.query.filter_by(id=rp_id, user_id=g.current_user.id).first()
    if not rp:
        return jsonify({"error": "Recurring payment not found."}), 404

    data = request.get_json(silent=True) or {}
    paid_date = date.today()
    if data.get("paid_date"):
        ok_d, d_err = parse_iso_date(data.get("paid_date"), "Payment date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        paid_date = d_err

    tx = Transaction(
        user_id=g.current_user.id,
        type="expense",
        category=rp.category,
        subcategory=rp.payment_type,
        amount=rp.amount,
        transaction_date=paid_date,
        payment_method=rp.payment_method,
        description=f"Recurring payment: {rp.title}",
        recurring_payment_id=rp.id,
    )
    rp.last_paid_date = paid_date
    rp.next_due_date = advance_due_date(rp.next_due_date, rp.frequency)

    db.session.add(tx)
    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"item": _serialize_recurring(rp), "transaction": tx.to_dict()}), 200


@recurring_bp.get("/upcoming")
@login_required
def list_upcoming_obligations():
    try:
        days = int(request.args.get("days", "30"))
    except ValueError:
        return jsonify({"error": "days must be an integer."}), 400
    if days < 1 or days > 180:
        return jsonify({"error": "days must be between 1 and 180."}), 400

    today = date.today()
    horizon = today + timedelta(days=days)
    items = RecurringPayment.query.filter_by(user_id=g.current_user.id, is_active=True).all()

    occurrences = []
    for rp in items:
        due = rp.next_due_date
        guard = 0
        while due and due <= horizon and guard < 60:
            guard += 1
            if due >= today:
                occurrences.append({
                    "recurring_id": rp.id,
                    "title": rp.title,
                    "category": rp.category,
                    "frequency": rp.frequency,
                    "amount": round(float(rp.amount), 2),
                    "due_date": due.isoformat(),
                    "days_until": (due - today).days,
                })
            due = advance_due_date(due, rp.frequency)

    occurrences.sort(key=lambda x: x["due_date"])
    total_due = round(sum(o["amount"] for o in occurrences), 2)
    return jsonify({
        "window_days": days,
        "occurrence_count": len(occurrences),
        "total_obligation": total_due,
        "occurrences": occurrences,
    }), 200
