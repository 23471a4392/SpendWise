import json
from flask import Blueprint, Response, g, jsonify, request
from extensions import db
from models.user import User, UserSession
from services.auth_service import log_audit
from services.backup_service import export_user_backup, restore_user_backup
from utils.auth_decorators import login_required
from utils.validators import (
    SUPPORTED_CURRENCIES,
    SUPPORTED_DATE_FORMATS,
    SUPPORTED_THEMES,
    validate_email,
    validate_password,
)

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@settings_bp.put("/profile")
@login_required
def update_profile():
    user = g.current_user
    data = request.get_json(silent=True) or {}

    if "full_name" in data:
        name = str(data.get("full_name", "")).strip()
        if len(name) < 2 or len(name) > 120:
            return jsonify({"error": "Full name must be between 2 and 120 characters."}), 400
        user.full_name = name

    if "email" in data:
        ok_email, email_or_err = validate_email(data.get("email", ""))
        if not ok_email:
            return jsonify({"error": email_or_err}), 400
        existing = User.query.filter(User.email == email_or_err, User.id != user.id).first()
        if existing:
            return jsonify({"error": "Email is already in use by another account."}), 409
        user.email = email_or_err

    if "currency" in data:
        curr = str(data.get("currency", "")).strip().upper()
        if curr not in SUPPORTED_CURRENCIES:
            return jsonify({"error": f"Unsupported currency. Choose from {sorted(SUPPORTED_CURRENCIES)}."}), 400
        user.currency = curr

    if "date_format" in data:
        df = str(data.get("date_format", "")).strip()
        if df not in SUPPORTED_DATE_FORMATS:
            return jsonify({"error": f"Unsupported date format."}), 400
        user.date_format = df

    if "theme_preference" in data:
        theme = str(data.get("theme_preference", "")).strip()
        if theme not in SUPPORTED_THEMES:
            return jsonify({"error": "Unsupported theme preference."}), 400
        user.theme_preference = theme

    if "phone" in data:
        user.phone = str(data.get("phone", "")).strip()[:30]
    if "bio" in data:
        user.bio = str(data.get("bio", "")).strip()[:500]

    db.session.commit()
    log_audit(user.id, "update_profile", "Updated profile and preferences")
    return jsonify({"user": user.to_dict()}), 200


@settings_bp.post("/password")
@login_required
def change_password():
    user = g.current_user
    data = request.get_json(silent=True) or {}
    current_pw = data.get("current_password", "")
    new_pw = data.get("new_password", "")

    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect."}), 400

    ok_pw, pw_err = validate_password(new_pw)
    if not ok_pw:
        return jsonify({"error": pw_err}), 400

    user.set_password(new_pw)
    # Revoke all other active sessions
    UserSession.query.filter(
        UserSession.user_id == user.id,
        UserSession.id != g.current_session.id,
        UserSession.is_revoked.is_(False),
    ).update({"is_revoked": True})
    db.session.commit()
    log_audit(user.id, "change_password", "Changed account password")
    return jsonify({"message": "Password updated successfully."}), 200


@settings_bp.get("/backup")
@login_required
def download_backup():
    payload = export_user_backup(g.current_user)
    raw = json.dumps(payload, indent=2)
    return Response(
        raw,
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=spendwise_backup.json"},
    )


@settings_bp.post("/restore")
@login_required
def restore_backup():
    data = request.get_json(silent=True)
    if data is None and request.files and "backup" in request.files:
        try:
            data = json.loads(request.files["backup"].read().decode("utf-8"))
        except Exception:
            return jsonify({"error": "Invalid JSON backup file."}), 400

    if not data:
        return jsonify({"error": "Backup JSON payload is required."}), 400

    ok, result = restore_user_backup(g.current_user, data)
    if not ok:
        return jsonify({"error": result}), 400

    log_audit(g.current_user.id, "restore_backup", "Restored account financial backup")
    return jsonify({"message": "Backup restored successfully.", "restored_counts": result}), 200


@settings_bp.delete("/account")
@login_required
def delete_account():
    user = g.current_user
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    if not user.check_password(password):
        return jsonify({"error": "Incorrect password. Account deletion cancelled."}), 400

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "Your account and all associated data have been permanently deleted."}), 200


@settings_bp.get("/data-summary")
@login_required
def get_account_data_summary():
    from models.finance import Budget, Category, Loan, RecurringPayment, SavingsGoal, Transaction
    from models.investment import InvestmentHolding

    uid = g.current_user.id
    tx_count = Transaction.query.filter_by(user_id=uid).count()
    receipt_count = Transaction.query.filter(Transaction.user_id == uid, Transaction.receipt_filename.isnot(None)).count()
    return jsonify({
        "transactions": tx_count,
        "receipts": receipt_count,
        "custom_categories": Category.query.filter_by(user_id=uid).count(),
        "budgets": Budget.query.filter_by(user_id=uid).count(),
        "savings_goals": SavingsGoal.query.filter_by(user_id=uid).count(),
        "recurring_payments": RecurringPayment.query.filter_by(user_id=uid).count(),
        "loans": Loan.query.filter_by(user_id=uid).count(),
        "investment_holdings": InvestmentHolding.query.filter_by(user_id=uid).count(),
    }), 200
