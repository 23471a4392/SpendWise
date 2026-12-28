import csv
import io
from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy import func
from extensions import db
from models.finance import Budget, Category, Loan, SavingsGoal, Transaction
from models.system import AppSetting, AuditLog
from models.user import User, UserSession
from services.auth_service import log_audit
from utils.auth_decorators import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/overview")
@admin_required
def admin_overview():
    total_users = User.query.count()
    active_users = User.query.filter_by(status="active").count()
    suspended_users = User.query.filter_by(status="suspended").count()
    admin_users = User.query.filter_by(role="admin").count()

    total_transactions = Transaction.query.count()
    total_income_vol = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.type == "income")
        .scalar()
    )
    total_expense_vol = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.type == "expense")
        .scalar()
    )
    total_budgets = Budget.query.count()
    total_goals = SavingsGoal.query.count()
    total_loans = Loan.query.count()

    top_categories = [
        {"category": cat, "count": cnt, "volume": round(float(vol), 2)}
        for cat, cnt, vol in (
            db.session.query(
                Transaction.category,
                func.count(Transaction.id),
                func.coalesce(func.sum(Transaction.amount), 0.0),
            )
            .group_by(Transaction.category)
            .order_by(func.count(Transaction.id).desc())
            .limit(8)
            .all()
        )
    ]

    recent_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(25).all()

    return jsonify({
        "platform_stats": {
            "total_users": total_users,
            "active_users": active_users,
            "suspended_users": suspended_users,
            "admin_users": admin_users,
            "total_transactions": total_transactions,
            "total_income_volume": round(total_income_vol, 2),
            "total_expense_volume": round(total_expense_vol, 2),
            "total_budgets": total_budgets,
            "total_goals": total_goals,
            "total_loans": total_loans,
        },
        "top_categories": top_categories,
        "recent_activity": [log.to_dict() for log in recent_logs],
    }), 200


@admin_bp.get("/users")
@admin_required
def list_users():
    search = request.args.get("search", "").strip()
    query = User.query
    if search:
        pat = f"%{search}%"
        query = query.filter((User.full_name.ilike(pat)) | (User.email.ilike(pat)))
    users = query.order_by(User.created_at.desc()).all()

    tx_counts = dict(
        db.session.query(Transaction.user_id, func.count(Transaction.id))
        .group_by(Transaction.user_id)
        .all()
    )
    tx_volumes = dict(
        db.session.query(Transaction.user_id, func.coalesce(func.sum(Transaction.amount), 0.0))
        .group_by(Transaction.user_id)
        .all()
    )
    budget_counts = dict(
        db.session.query(Budget.user_id, func.count(Budget.id))
        .group_by(Budget.user_id)
        .all()
    )

    items = []
    for u in users:
        d = u.to_dict()
        d["transaction_count"] = int(tx_counts.get(u.id, 0))
        d["transaction_volume"] = round(float(tx_volumes.get(u.id, 0.0)), 2)
        d["budget_count"] = int(budget_counts.get(u.id, 0))
        items.append(d)

    return jsonify({"users": items}), 200


@admin_bp.patch("/users/<int:user_id>")
@admin_required
def update_user_account(user_id: int):
    target = db.session.get(User, user_id)
    if not target:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    if "status" in data:
        new_status = str(data["status"]).strip().lower()
        if new_status not in ("active", "suspended"):
            return jsonify({"error": "Status must be 'active' or 'suspended'."}), 400
        if target.id == g.current_user.id and new_status == "suspended":
            return jsonify({"error": "You cannot suspend your own admin account."}), 400
        target.status = new_status
        if new_status == "suspended":
            UserSession.query.filter_by(user_id=target.id, is_revoked=False).update({"is_revoked": True})

    if "role" in data:
        new_role = str(data["role"]).strip().lower()
        if new_role not in ("user", "admin"):
            return jsonify({"error": "Role must be 'user' or 'admin'."}), 400
        if target.id == g.current_user.id and new_role != "admin":
            return jsonify({"error": "You cannot remove your own admin privileges."}), 400
        target.role = new_role

    db.session.commit()
    log_audit(g.current_user.id, "admin_update_user", f"Updated user #{target.id} ({target.status}/{target.role})")
    return jsonify({"user": target.to_dict()}), 200


@admin_bp.get("/categories")
@admin_required
def list_system_categories():
    cats = Category.query.filter_by(is_system=True).order_by(Category.type.asc(), Category.name.asc()).all()
    return jsonify({"categories": [c.to_dict() for c in cats]}), 200


@admin_bp.post("/categories")
@admin_required
def create_system_category():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    cat_type = str(data.get("type", "expense")).strip().lower()
    if not name or len(name) > 80:
        return jsonify({"error": "Category name is required."}), 400
    if cat_type not in ("income", "expense"):
        return jsonify({"error": "Type must be 'income' or 'expense'."}), 400

    existing = Category.query.filter_by(is_system=True, name=name, type=cat_type).first()
    if existing:
        return jsonify({"error": "System category already exists."}), 409

    subs = data.get("subcategories", [])
    if isinstance(subs, str):
        subs = [s.strip() for s in subs.split(",") if s.strip()]

    cat = Category(
        user_id=None,
        name=name,
        type=cat_type,
        icon=str(data.get("icon", "tag")).strip()[:40] or "tag",
        color=str(data.get("color", "#10B981")).strip()[:20] or "#10B981",
        is_system=True,
    )
    cat.set_subcategories(subs)
    db.session.add(cat)
    db.session.commit()
    log_audit(g.current_user.id, "admin_create_category", f"Created system category {name}")
    return jsonify({"category": cat.to_dict()}), 201


@admin_bp.put("/categories/<int:cat_id>")
@admin_required
def update_system_category(cat_id: int):
    cat = Category.query.filter_by(id=cat_id, is_system=True).first()
    if not cat:
        return jsonify({"error": "System category not found."}), 404
    data = request.get_json(silent=True) or {}
    if "name" in data and str(data["name"]).strip():
        cat.name = str(data["name"]).strip()[:80]
    if "subcategories" in data:
        subs = data.get("subcategories", [])
        if isinstance(subs, str):
            subs = [s.strip() for s in subs.split(",") if s.strip()]
        cat.set_subcategories(subs)
    if "color" in data and str(data["color"]).strip():
        cat.color = str(data["color"]).strip()[:20]
    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 200


@admin_bp.delete("/categories/<int:cat_id>")
@admin_required
def delete_system_category(cat_id: int):
    cat = Category.query.filter_by(id=cat_id, is_system=True).first()
    if not cat:
        return jsonify({"error": "System category not found."}), 404
    db.session.delete(cat)
    db.session.commit()
    return jsonify({"message": "System category deleted."}), 200


@admin_bp.get("/settings")
@admin_required
def get_admin_settings():
    settings = AppSetting.query.order_by(AppSetting.key.asc()).all()
    return jsonify({"settings": [s.to_dict() for s in settings]}), 200


@admin_bp.put("/settings")
@admin_required
def update_admin_settings():
    data = request.get_json(silent=True) or {}
    updates = data.get("settings", data)
    if not isinstance(updates, dict):
        return jsonify({"error": "Invalid settings payload."}), 400

    for key, val in updates.items():
        setting = AppSetting.query.filter_by(key=str(key)).first()
        if setting:
            setting.value = str(val)
        else:
            db.session.add(AppSetting(key=str(key)[:80], value=str(val)))
    db.session.commit()
    log_audit(g.current_user.id, "admin_update_settings", "Updated platform settings")
    settings = AppSetting.query.order_by(AppSetting.key.asc()).all()
    return jsonify({"settings": [s.to_dict() for s in settings]}), 200


@admin_bp.get("/audit-logs/export")
@admin_required
def export_audit_logs_csv():
    action_filter = request.args.get("action", "").strip()
    query = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    if action_filter:
        query = query.filter(AuditLog.action == action_filter)
    logs = query.limit(1000).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "user_id", "action", "details", "created_at"])
    for log in logs:
        writer.writerow([
            log.id,
            log.user_id if log.user_id is not None else "",
            log.action,
            log.details,
            log.created_at.isoformat() if log.created_at else "",
        ])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=spendwise_audit_logs.csv"},
    )
