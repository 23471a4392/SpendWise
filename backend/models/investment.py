from extensions import db
from models.user import utcnow


class InvestmentHolding(db.Model):
    __tablename__ = "investment_holdings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    asset_type = db.Column(db.String(40), nullable=False, default="Equity")  # Equity, ETF, Bond, Mutual Fund, Crypto, Real Estate, Commodity
    quantity = db.Column(db.Float, nullable=False, default=0.0)
    avg_cost_price = db.Column(db.Float, nullable=False, default=0.0)
    current_price = db.Column(db.Float, nullable=False, default=0.0)
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    trades = db.relationship(
        "InvestmentTransaction",
        backref="holding",
        cascade="all, delete-orphan",
        order_by="InvestmentTransaction.trade_date.desc()",
        lazy=True,
    )

    def to_dict(self, include_trades: bool = False) -> dict:
        qty = float(self.quantity or 0)
        avg_cost = float(self.avg_cost_price or 0)
        curr_price = float(self.current_price or 0)
        cost_basis = round(qty * avg_cost, 2)
        market_value = round(qty * curr_price, 2)
        gain_loss = round(market_value - cost_basis, 2)
        gain_loss_pct = round((gain_loss / cost_basis) * 100, 2) if cost_basis > 0 else 0.0
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "symbol": self.symbol,
            "name": self.name,
            "asset_type": self.asset_type,
            "quantity": round(qty, 6),
            "avg_cost_price": round(avg_cost, 4),
            "current_price": round(curr_price, 4),
            "cost_basis": cost_basis,
            "market_value": market_value,
            "unrealized_gain_loss": gain_loss,
            "unrealized_gain_loss_pct": gain_loss_pct,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_trades:
            data["trades"] = [t.to_dict() for t in self.trades]
        return data


class InvestmentTransaction(db.Model):
    __tablename__ = "investment_transactions"

    id = db.Column(db.Integer, primary_key=True)
    holding_id = db.Column(db.Integer, db.ForeignKey("investment_holdings.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action = db.Column(db.String(20), nullable=False)  # buy, sell, dividend
    quantity = db.Column(db.Float, nullable=False, default=0.0)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    trade_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "holding_id": self.holding_id,
            "action": self.action,
            "quantity": round(float(self.quantity or 0), 6),
            "unit_price": round(float(self.unit_price or 0), 4),
            "total_amount": round(float(self.total_amount or 0), 2),
            "trade_date": self.trade_date.isoformat() if self.trade_date else None,
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
