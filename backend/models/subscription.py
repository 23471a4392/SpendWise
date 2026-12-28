from datetime import date
from extensions import db
from models.user import utcnow


class Subscription(db.Model):
    __tablename__ = "subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    service_name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Entertainment")
    billing_cycle = db.Column(db.String(20), nullable=False, default="monthly")  # weekly, monthly, quarterly, yearly
    amount = db.Column(db.Float, nullable=False)
    next_renewal_date = db.Column(db.Date, nullable=False)
    cancel_notice_days = db.Column(db.Integer, nullable=False, default=7)
    auto_renew = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(20), nullable=False, default="active")  # active, paused, cancelled
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def monthly_equivalent(self) -> float:
        amt = float(self.amount or 0)
        if self.billing_cycle == "weekly":
            return round(amt * 4.333, 2)
        if self.billing_cycle == "quarterly":
            return round(amt / 3.0, 2)
        if self.billing_cycle == "yearly":
            return round(amt / 12.0, 2)
        return round(amt, 2)

    def annual_equivalent(self) -> float:
        return round(self.monthly_equivalent() * 12.0, 2)

    def to_dict(self) -> dict:
        today = date.today()
        days_until = (self.next_renewal_date - today).days if self.next_renewal_date else 0
        cancel_alert = (
            self.status == "active"
            and self.auto_renew
            and 0 <= days_until <= self.cancel_notice_days
        )
        return {
            "id": self.id,
            "service_name": self.service_name,
            "category": self.category,
            "billing_cycle": self.billing_cycle,
            "amount": round(float(self.amount or 0), 2),
            "monthly_equivalent": self.monthly_equivalent(),
            "annual_equivalent": self.annual_equivalent(),
            "next_renewal_date": self.next_renewal_date.isoformat() if self.next_renewal_date else None,
            "days_until_renewal": days_until,
            "cancel_notice_days": self.cancel_notice_days,
            "cancel_window_alert": cancel_alert,
            "auto_renew": self.auto_renew,
            "status": self.status,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
