from extensions import db
from models.user import utcnow


class FinancialAccount(db.Model):
    __tablename__ = "financial_accounts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    account_type = db.Column(db.String(40), nullable=False, default="Checking")  # Checking, Savings, Credit Card, Cash Wallet, Brokerage
    institution = db.Column(db.String(120), nullable=False, default="")
    last4 = db.Column(db.String(4), nullable=False, default="")
    balance = db.Column(db.Float, nullable=False, default=0.0)
    credit_limit = db.Column(db.Float, nullable=False, default=0.0)
    currency = db.Column(db.String(10), nullable=False, default="USD")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        bal = round(float(self.balance or 0), 2)
        lim = round(float(self.credit_limit or 0), 2)
        util_pct = round((abs(bal) / lim) * 100, 1) if self.account_type == "Credit Card" and lim > 0 else None
        return {
            "id": self.id,
            "name": self.name,
            "account_type": self.account_type,
            "institution": self.institution or "",
            "last4": self.last4 or "",
            "balance": bal,
            "credit_limit": lim,
            "utilization_pct": util_pct,
            "currency": self.currency,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AccountTransfer(db.Model):
    __tablename__ = "account_transfers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    from_account_id = db.Column(db.Integer, db.ForeignKey("financial_accounts.id", ondelete="CASCADE"), nullable=False)
    to_account_id = db.Column(db.Integer, db.ForeignKey("financial_accounts.id", ondelete="CASCADE"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    transfer_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from_account_id": self.from_account_id,
            "to_account_id": self.to_account_id,
            "amount": round(float(self.amount or 0), 2),
            "transfer_date": self.transfer_date.isoformat() if self.transfer_date else None,
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
