from extensions import db
from models.user import utcnow


class NotificationPreference(db.Model):
    __tablename__ = "notification_preferences"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    email_alerts_enabled = db.Column(db.Boolean, nullable=False, default=True)
    budget_alerts_enabled = db.Column(db.Boolean, nullable=False, default=True)
    recurring_reminders_enabled = db.Column(db.Boolean, nullable=False, default=True)
    loan_reminders_enabled = db.Column(db.Boolean, nullable=False, default=True)
    milestone_alerts_enabled = db.Column(db.Boolean, nullable=False, default=True)
    weekly_digest_enabled = db.Column(db.Boolean, nullable=False, default=True)
    digest_day = db.Column(db.String(15), nullable=False, default="Monday")
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "email_alerts_enabled": self.email_alerts_enabled,
            "budget_alerts_enabled": self.budget_alerts_enabled,
            "recurring_reminders_enabled": self.recurring_reminders_enabled,
            "loan_reminders_enabled": self.loan_reminders_enabled,
            "milestone_alerts_enabled": self.milestone_alerts_enabled,
            "weekly_digest_enabled": self.weekly_digest_enabled,
            "digest_day": self.digest_day,
        }
