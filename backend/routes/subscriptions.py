from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import Transaction
from models.subscription import Subscription
from services.finance_calc import advance_due_date
from utils.auth_decorators import login_required
from utils.validators import RECURRING_FREQUENCIES, parse_iso_date, parse_positive_amount

subscriptions_bp = Blueprint("subscriptions", __name__, url_prefix="/api/subscriptions")


@subscriptions_bp.get("")
@login_required
def list_subscriptions():
    items = (
        Subscription.query.filter_by(user_id=g.current_user.id)
        .order_by(Subscription.status.asc(), Subscription.next_renewal_date.asc())
        .all()
    )
    serialized = [s.to_dict() for s in items]
    active = [s for s in serialized if s["status"] == "active"]
    monthly_total = round(sum(s["monthly_equivalent"] for s in active), 2)
    annual_total = round(sum(s["annual_equivalent"] for s in active), 2)
    cancel_alerts = [s for s in active if s["cancel_window_alert"]]

    return jsonify({
        "subscriptions": serialized,
        "summary": {
            "active_count": len(active),
            "paused_count": sum(1 for s in serialized if s["status"] == "paused"),
            "cancelled_count": sum(1 for s in serialized if s["status"] == "cancelled"),
            "monthly_total": monthly_total,
            "annual_total": annual_total,
            "cancel_alert_count": len(cancel_alerts),
        },
    }), 200


@subscriptions_bp.post("")
@login_required
def create_subscription():
    data = request.get_json(silent=True) or {}
    service_name = str(data.get("service_name", "")).strip()
    if not service_name or len(service_name) > 120:
        return jsonify({"error": "Service name is required (max 120 characters)."}), 400

    ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Subscription amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    cycle = str(data.get("billing_cycle", "monthly")).strip().lower()
    if cycle not in RECURRING_FREQUENCIES:
        return jsonify({"error": "Billing cycle must be weekly, monthly, quarterly, or yearly."}), 400

    ok_d, renewal_date = parse_iso_date(data.get("next_renewal_date"), "Next renewal date")
    if not ok_d:
        return jsonify({"error": renewal_date}), 400

    try:
        notice_days = max(0, min(60, int(data.get("cancel_notice_days", 7))))
    except (TypeError, ValueError):
        notice_days = 7

    sub = Subscription(
        user_id=g.current_user.id,
        service_name=service_name,
        category=str(data.get("category", "Entertainment")).strip()[:80] or "Entertainment",
        billing_cycle=cycle,
        amount=amt_or_err,
        next_renewal_date=renewal_date,
        cancel_notice_days=notice_days,
        auto_renew=bool(data.get("auto_renew", True)),
        status=str(data.get("status", "active")).strip().lower() if data.get("status") in {"active", "paused", "cancelled"} else "active",
        notes=str(data.get("notes", "")).strip()[:255],
    )
    db.session.add(sub)
    db.session.commit()
    return jsonify({"subscription": sub.to_dict()}), 201


@subscriptions_bp.put("/<int:sub_id>")
@login_required
def update_subscription(sub_id: int):
    sub = Subscription.query.filter_by(id=sub_id, user_id=g.current_user.id).first()
    if not sub:
        return jsonify({"error": "Subscription not found."}), 404

    data = request.get_json(silent=True) or {}
    if "service_name" in data and str(data["service_name"]).strip():
        sub.service_name = str(data["service_name"]).strip()[:120]
    if "category" in data and str(data["category"]).strip():
        sub.category = str(data["category"]).strip()[:80]
    if "amount" in data:
        ok_a, a_err = parse_positive_amount(data["amount"], "Subscription amount")
        if not ok_a:
            return jsonify({"error": a_err}), 400
        sub.amount = a_err
    if "billing_cycle" in data:
        cycle = str(data["billing_cycle"]).strip().lower()
        if cycle not in RECURRING_FREQUENCIES:
            return jsonify({"error": "Invalid billing cycle."}), 400
        sub.billing_cycle = cycle
    if "next_renewal_date" in data:
        ok_d, d_err = parse_iso_date(data["next_renewal_date"], "Next renewal date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        sub.next_renewal_date = d_err
    if "status" in data and data["status"] in {"active", "paused", "cancelled"}:
        sub.status = data["status"]
    if "auto_renew" in data:
        sub.auto_renew = bool(data["auto_renew"])
    if "notes" in data:
        sub.notes = str(data["notes"]).strip()[:255]

    db.session.commit()
    return jsonify({"subscription": sub.to_dict()}), 200


@subscriptions_bp.post("/<int:sub_id>/renew")
@login_required
def record_renewal(sub_id: int):
    sub = Subscription.query.filter_by(id=sub_id, user_id=g.current_user.id).first()
    if not sub:
        return jsonify({"error": "Subscription not found."}), 404

    tx = Transaction(
        user_id=g.current_user.id,
        type="expense",
        category=sub.category,
        subcategory="Subscription",
        amount=sub.amount,
        transaction_date=date.today(),
        payment_method="Credit Card",
        description=f"Subscription renewal: {sub.service_name}",
    )
    sub.next_renewal_date = advance_due_date(sub.next_renewal_date, sub.billing_cycle)
    db.session.add(tx)
    db.session.commit()
    return jsonify({"subscription": sub.to_dict(), "transaction": tx.to_dict()}), 200


@subscriptions_bp.delete("/<int:sub_id>")
@login_required
def delete_subscription(sub_id: int):
    sub = Subscription.query.filter_by(id=sub_id, user_id=g.current_user.id).first()
    if not sub:
        return jsonify({"error": "Subscription not found."}), 404
    db.session.delete(sub)
    db.session.commit()
    return jsonify({"message": "Subscription deleted."}), 200
