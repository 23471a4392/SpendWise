from flask import Blueprint, g, jsonify
from extensions import db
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


@notifications_bp.get("/summary")
@login_required
def notifications_summary_counts():
    items = Notification.query.filter_by(user_id=g.current_user.id).all()
    by_type = {}
    unread_total = 0
    for n in items:
        slot = by_type.setdefault(n.type, {"total": 0, "unread": 0})
        slot["total"] += 1
        if not n.is_read:
            slot["unread"] += 1
            unread_total += 1
    return jsonify({
        "total": len(items),
        "unread": unread_total,
        "by_type": by_type,
    }), 200
