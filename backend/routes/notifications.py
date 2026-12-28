from datetime import date, timedelta
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import RecurringPayment, Transaction
from models.notification_pref import NotificationPreference
from models.system import Notification
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications_bp.get("")
@login_required
def list_notifications():
    sync_user_notifications(g.current_user.id)
    items = (
        Notification.query.filter_by(user_id=g.current_user.id)
        .order_by(Notification.is_read.asc(), Notification.created_at.desc())
        .limit(100)
        .all()
    )
    unread_count = Notification.query.filter_by(user_id=g.current_user.id, is_read=False).count()
    return jsonify({
        "notifications": [n.to_dict() for n in items],
        "unread_count": unread_count,
    }), 200


@notifications_bp.post("/<int:notif_id>/read")
@login_required
def mark_notification_read(notif_id: int):
    notif = Notification.query.filter_by(id=notif_id, user_id=g.current_user.id).first()
    if not notif:
        return jsonify({"error": "Notification not found."}), 404
    notif.is_read = True
    db.session.commit()
    return jsonify({"notification": notif.to_dict()}), 200


@notifications_bp.post("/read-all")
@login_required
def mark_all_read():
    Notification.query.filter_by(user_id=g.current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read."}), 200


@notifications_bp.delete("/<int:notif_id>")
@login_required
def delete_notification(notif_id: int):
    notif = Notification.query.filter_by(id=notif_id, user_id=g.current_user.id).first()
    if not notif:
        return jsonify({"error": "Notification not found."}), 404
    db.session.delete(notif)
    db.session.commit()
    return jsonify({"message": "Notification deleted."}), 200


def _get_or_create_prefs(user_id: int) -> NotificationPreference:
    prefs = NotificationPreference.query.filter_by(user_id=user_id).first()
    if not prefs:
        prefs = NotificationPreference(user_id=user_id)
        db.session.add(prefs)
        db.session.commit()
    return prefs


@notifications_bp.get("/preferences")
@login_required
def get_notification_preferences():
    prefs = _get_or_create_prefs(g.current_user.id)
    return jsonify({"preferences": prefs.to_dict()}), 200


@notifications_bp.put("/preferences")
@login_required
def update_notification_preferences():
    prefs = _get_or_create_prefs(g.current_user.id)
    data = request.get_json(silent=True) or {}
    for field in (
        "email_alerts_enabled",
        "budget_alerts_enabled",
        "recurring_reminders_enabled",
        "loan_reminders_enabled",
        "milestone_alerts_enabled",
        "weekly_digest_enabled",
    ):
        if field in data:
            setattr(prefs, field, bool(data[field]))

    if "digest_day" in data:
        day = str(data["digest_day"]).strip()
        if day in {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}:
            prefs.digest_day = day

    db.session.commit()
    return jsonify({"preferences": prefs.to_dict()}), 200


@notifications_bp.post("/digest-preview")
@login_required
def preview_weekly_digest():
    user = g.current_user
    today = date.today()
    week_ago = today - timedelta(days=7)
    week_ahead = today + timedelta(days=7)

    recent_txs = Transaction.query.filter(
        Transaction.user_id == user.id,
        Transaction.transaction_date >= week_ago,
        Transaction.transaction_date <= today,
    ).all()
    week_income = round(sum(float(t.amount) for t in recent_txs if t.type == "income"), 2)
    week_expense = round(sum(float(t.amount) for t in recent_txs if t.type == "expense"), 2)

    upcoming_bills = RecurringPayment.query.filter(
        RecurringPayment.user_id == user.id,
        RecurringPayment.is_active.is_(True),
        RecurringPayment.next_due_date >= today,
        RecurringPayment.next_due_date <= week_ahead,
    ).all()

    unread_alerts = Notification.query.filter_by(user_id=user.id, is_read=False).count()

    return jsonify({
        "digest": {
            "recipient": user.email,
            "period": f"{week_ago.isoformat()} to {today.isoformat()}",
            "weekly_income": week_income,
            "weekly_expense": week_expense,
            "net_weekly_cashflow": round(week_income - week_expense, 2),
            "transaction_count": len(recent_txs),
            "upcoming_bills_count": len(upcoming_bills),
            "upcoming_bills": [b.to_dict() for b in upcoming_bills],
            "unread_alerts_count": unread_alerts,
        }
    }), 200
