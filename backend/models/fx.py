from extensions import db
from models.user import utcnow


class ExchangeRate(db.Model):
    __tablename__ = "exchange_rates"
    __table_args__ = (
        db.UniqueConstraint("user_id", "base_currency", "quote_currency", name="uq_user_fx_pair"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    base_currency = db.Column(db.String(10), nullable=False)
    quote_currency = db.Column(db.String(10), nullable=False)
    rate = db.Column(db.Float, nullable=False)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "base_currency": self.base_currency,
            "quote_currency": self.quote_currency,
            "rate": round(float(self.rate or 0), 6),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FxLedgerEntry(db.Model):
    __tablename__ = "fx_ledger_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    from_currency = db.Column(db.String(10), nullable=False)
    to_currency = db.Column(db.String(10), nullable=False)
    from_amount = db.Column(db.Float, nullable=False)
    rate_used = db.Column(db.Float, nullable=False)
    to_amount = db.Column(db.Float, nullable=False)
    entry_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from_currency": self.from_currency,
            "to_currency": self.to_currency,
            "from_amount": round(float(self.from_amount or 0), 2),
            "rate_used": round(float(self.rate_used or 0), 6),
            "to_amount": round(float(self.to_amount or 0), 2),
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
