import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
import jwt
from flask import current_app
from extensions import db
from models.user import User, UserSession, PasswordResetToken, utcnow
from models.system import AuditLog


def issue_session_token(user: User, user_agent: str = "", ip_address: str = "") -> tuple[str, UserSession]:
    now = utcnow()
    expires_at = now + current_app.config["TOKEN_EXPIRY_DELTA"]
    jti = uuid.uuid4().hex

    session_record = UserSession(
        user_id=user.id,
        jti=jti,
        user_agent=(user_agent or "")[:255],
        ip_address=(ip_address or "")[:64],
        is_revoked=False,
        expires_at=expires_at,
    )
    user.last_login_at = now
    db.session.add(session_record)
    db.session.commit()

    payload = {
        "sub": str(user.id),
        "jti": jti,
        "role": user.role,
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": int((datetime.now(timezone.utc) + current_app.config["TOKEN_EXPIRY_DELTA"]).timestamp()),
    }
    token = jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")
    return token, session_record


def create_password_reset_token(user: User) -> str:
    raw_token = secrets.token_urlsafe(24)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = utcnow() + timedelta(minutes=30)

    # Invalidate previous unused tokens
    PasswordResetToken.query.filter_by(user_id=user.id, used_at=None).update({"used_at": utcnow()})
    record = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.session.add(record)
    db.session.commit()
    return raw_token


def verify_and_use_reset_token(email: str, raw_token: str, new_password: str) -> tuple[bool, str]:
    user = User.query.filter_by(email=email.strip().lower()).first()
    if not user:
        return False, "Invalid reset token or email."

    token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
    record = (
        PasswordResetToken.query.filter_by(user_id=user.id, token_hash=token_hash, used_at=None)
        .order_by(PasswordResetToken.created_at.desc())
        .first()
    )
    if not record or record.expires_at < utcnow():
        return False, "Reset token is invalid or has expired."

    user.set_password(new_password)
    record.used_at = utcnow()
    # Revoke active sessions on password reset
    UserSession.query.filter_by(user_id=user.id, is_revoked=False).update({"is_revoked": True})
    db.session.commit()
    log_audit(user.id, "password_reset", "User completed password reset")
    return True, "Password has been reset successfully."


def log_audit(user_id: int | None, action: str, details: str = "") -> None:
    try:
        db.session.add(AuditLog(user_id=user_id, action=action[:80], details=details[:255]))
        db.session.commit()
    except Exception:
        db.session.rollback()
