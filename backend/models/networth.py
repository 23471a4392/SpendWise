from extensions import db
from models.user import utcnow


class NetWorthSnapshot(db.Model):
    __tablename__ = "net_worth_snapshots"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    snapshot_date = db.Column(db.Date, nullable=False, index=True)
    cash_balance = db.Column(db.Float, nullable=False, default=0.0)
    savings_total = db.Column(db.Float, nullable=False, default=0.0)
    investments_total = db.Column(db.Float, nullable=False, default=0.0)
    liabilities_total = db.Column(db.Float, nullable=False, default=0.0)
    net_worth = db.Column(db.Float, nullable=False, default=0.0)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        assets = round(max(0.0, float(self.cash_balance)) + float(self.savings_total) + float(self.investments_total), 2)
        return {
            "id": self.id,
            "snapshot_date": self.snapshot_date.isoformat() if self.snapshot_date else None,
            "cash_balance": round(float(self.cash_balance or 0), 2),
            "savings_total": round(float(self.savings_total or 0), 2),
            "investments_total": round(float(self.investments_total or 0), 2),
            "total_assets": assets,
            "liabilities_total": round(float(self.liabilities_total or 0), 2),
            "net_worth": round(float(self.net_worth or 0), 2),
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
