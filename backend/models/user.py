from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    status = db.Column(db.String(20), nullable=False, default="active")
    currency = db.Column(db.String(10), nullable=False, default="USD")
    date_format = db.Column(db.String(20), nullable=False, default="YYYY-MM-DD")
    theme_preference = db.Column(db.String(30), nullable=False, default="charcoal-emerald")
    phone = db.Column(db.String(30), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    sessions = db.relationship("UserSession", backref="user", cascade="all, delete-orphan", lazy=True)
    reset_tokens = db.relationship("PasswordResetToken", backref="user", cascade="all, delete-orphan", lazy=True)
    transactions = db.relationship("Transaction", backref="user", cascade="all, delete-orphan", lazy=True)
    budgets = db.relationship("Budget", backref="user", cascade="all, delete-orphan", lazy=True)
    savings_goals = db.relationship("SavingsGoal", backref="user", cascade="all, delete-orphan", lazy=True)
    recurring_payments = db.relationship("RecurringPayment", backref="user", cascade="all, delete-orphan", lazy=True)
    loans = db.relationship("Loan", backref="user", cascade="all, delete-orphan", lazy=True)
    notifications = db.relationship("Notification", backref="user", cascade="all, delete-orphan", lazy=True)
    categories = db.relationship("Category", backref="user", cascade="all, delete-orphan", lazy=True)
    income_sources = db.relationship("IncomeSource", backref="user", cascade="all, delete-orphan", lazy=True)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "status": self.status,
            "currency": self.currency,
            "date_format": self.date_format,
            "theme_preference": self.theme_preference,
            "phone": self.phone or "",
            "bio": self.bio or "",
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class UserSession(db.Model):
    __tablename__ = "user_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_agent = db.Column(db.String(255), default="")
    ip_address = db.Column(db.String(64), default="")
    is_revoked = db.Column(db.Boolean, nullable=False, default=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "jti": self.jti,
            "user_agent": self.user_agent or "",
            "ip_address": self.ip_address or "",
            "is_revoked": self.is_revoked,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
