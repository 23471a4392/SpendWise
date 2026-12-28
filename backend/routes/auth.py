from flask import Blueprint, current_app, g, jsonify, request
from extensions import db
from models.user import User, UserSession
from services.auth_service import (
    create_password_reset_token,
    issue_session_token,
    log_audit,
    verify_and_use_reset_token,
)
from services.notification_service import sync_user_notifications
from services.seed_service import get_app_setting
from utils.auth_decorators import login_required
from utils.rate_limiter import rate_limit
from utils.validators import validate_email, validate_password

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
@rate_limit(max_requests=20, window_seconds=60, config_key="RATE_LIMIT_AUTH_MAX")
def register():
    if get_app_setting("registration_enabled", "true").lower() != "true":
        return jsonify({"error": "New registrations are currently disabled by the administrator."}), 403

    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    if len(full_name) < 2 or len(full_name) > 120:
        return jsonify({"error": "Full name must be between 2 and 120 characters."}), 400

    ok_email, email_or_err = validate_email(data.get("email", ""))
    if not ok_email:
        return jsonify({"error": email_or_err}), 400

    password = data.get("password", "")
    ok_pw, pw_err = validate_password(password)
    if not ok_pw:
        return jsonify({"error": pw_err}), 400

    if User.query.filter_by(email=email_or_err).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    default_currency = get_app_setting("default_currency", "USD")
    user = User(
        full_name=full_name,
        email=email_or_err,
        role="user",
        status="active",
        currency=default_currency or "USD",
        date_format="YYYY-MM-DD",
        theme_preference="charcoal-emerald",
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token, _ = issue_session_token(
        user,
        user_agent=request.headers.get("User-Agent", ""),
        ip_address=request.remote_addr or "",
    )
    log_audit(user.id, "register", f"Registered account {user.email}")
    return jsonify({"token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
@rate_limit(max_requests=20, window_seconds=60, config_key="RATE_LIMIT_AUTH_MAX")
def login():
    data = request.get_json(silent=True) or {}
    ok_email, email_or_err = validate_email(data.get("email", ""))
    if not ok_email:
        return jsonify({"error": email_or_err}), 400

    password = data.get("password", "")
    if not password:
        return jsonify({"error": "Password is required."}), 400

    user = User.query.filter_by(email=email_or_err).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    if user.status != "active":
        return jsonify({"error": "Your account has been suspended. Please contact an administrator."}), 403

    token, _ = issue_session_token(
        user,
        user_agent=request.headers.get("User-Agent", ""),
        ip_address=request.remote_addr or "",
    )
    sync_user_notifications(user.id)
    log_audit(user.id, "login", "User signed in")
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.post("/logout")
@login_required
def logout():
    g.current_session.is_revoked = True
    db.session.commit()
    log_audit(g.current_user.id, "logout", "User signed out")
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.get("/me")
@login_required
def me():
    sessions = (
        UserSession.query.filter_by(user_id=g.current_user.id, is_revoked=False)
        .order_by(UserSession.created_at.desc())
        .limit(10)
        .all()
    )
    session_list = []
    for s in sessions:
        d = s.to_dict()
        d["is_current"] = s.id == g.current_session.id
        session_list.append(d)

    return jsonify({
        "user": g.current_user.to_dict(),
        "sessions": session_list,
        "platform_notice": get_app_setting("platform_notice", ""),
    }), 200


@auth_bp.delete("/sessions/<int:session_id>")
@login_required
def revoke_session(session_id: int):
    session_obj = UserSession.query.filter_by(id=session_id, user_id=g.current_user.id).first()
    if not session_obj:
        return jsonify({"error": "Session not found."}), 404
    session_obj.is_revoked = True
    db.session.commit()
    return jsonify({"message": "Session revoked."}), 200


@auth_bp.post("/forgot-password")
@rate_limit(max_requests=10, window_seconds=60, config_key="RATE_LIMIT_AUTH_MAX")
def forgot_password():
    data = request.get_json(silent=True) or {}
    ok_email, email_or_err = validate_email(data.get("email", ""))
    if not ok_email:
        return jsonify({"error": email_or_err}), 400

    user = User.query.filter_by(email=email_or_err).first()
    response = {
        "message": "If an account exists for that email, a password reset token has been generated (valid for 30 minutes)."
    }
    if user:
        raw_token = create_password_reset_token(user)
        log_audit(user.id, "forgot_password", "Generated password reset token")
        # In local/dev environment, expose reset token so local users & QA can complete reset workflow
        if current_app.config.get("DEBUG") or current_app.config.get("TESTING") or current_app.config.get("ENV", "development") != "production":
            response["reset_token"] = raw_token
    return jsonify(response), 200


@auth_bp.post("/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    ok_email, email_or_err = validate_email(data.get("email", ""))
    if not ok_email:
        return jsonify({"error": email_or_err}), 400

    reset_token = str(data.get("token", "")).strip()
    if not reset_token:
        return jsonify({"error": "Reset token is required."}), 400

    new_password = data.get("new_password", "")
    ok_pw, pw_err = validate_password(new_password)
    if not ok_pw:
        return jsonify({"error": pw_err}), 400

    ok, msg = verify_and_use_reset_token(email_or_err, reset_token, new_password)
    if not ok:
        return jsonify({"error": msg}), 400
    return jsonify({"message": msg}), 200
