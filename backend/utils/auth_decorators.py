from functools import wraps
from datetime import datetime, timezone
import jwt
from flask import current_app, g, jsonify, request
from models.user import User, UserSession, utcnow


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            current_app.config["JWT_SECRET_KEY"],
            algorithms=["HS256"],
        )
    except jwt.PyJWTError:
        return None


def extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    token_param = request.args.get("token")
    if token_param:
        return token_param.strip()
    return None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication required."}), 401

        payload = decode_token(token)
        if not payload:
            return jsonify({"error": "Invalid or expired authentication token."}), 401

        jti = payload.get("jti")
        user_id = payload.get("sub")
        if not jti or not user_id:
            return jsonify({"error": "Malformed authentication token."}), 401

        session_obj = UserSession.query.filter_by(jti=jti, user_id=int(user_id)).first()
        now = utcnow()
        if not session_obj or session_obj.is_revoked or session_obj.expires_at < now:
            return jsonify({"error": "Session has expired or been revoked."}), 401

        from extensions import db
        user = db.session.get(User, int(user_id))
        if not user:
            return jsonify({"error": "User account not found."}), 401
        if user.status != "active":
            return jsonify({"error": "Account is suspended. Please contact support."}), 403

        g.current_user = user
        g.current_session = session_obj
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if g.current_user.role != "admin":
            return jsonify({"error": "Administrator privileges required."}), 403
        return fn(*args, **kwargs)

    return wrapper
