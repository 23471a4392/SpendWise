import json
from extensions import db
from models.user import utcnow


class SplitGroup(db.Model):
    __tablename__ = "split_groups"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    members_json = db.Column(db.Text, nullable=False, default="[]")
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    expenses = db.relationship(
        "SplitExpense",
        backref="group",
        cascade="all, delete-orphan",
        order_by="SplitExpense.expense_date.desc()",
        lazy=True,
    )

    def get_members(self) -> list[str]:
        try:
            items = json.loads(self.members_json or "[]")
            return [str(m).strip() for m in items if str(m).strip()]
        except Exception:
            return []

    def set_members(self, members: list[str]) -> None:
        cleaned = list(dict.fromkeys(str(m).strip() for m in (members or []) if str(m).strip()))
        self.members_json = json.dumps(cleaned)

    def to_dict(self, include_expenses: bool = False) -> dict:
        members = self.get_members()
        balances = {m: 0.0 for m in members}
        total_spend = 0.0

        for exp in self.expenses:
            amt = float(exp.amount or 0)
            total_spend += amt
            balances[exp.paid_by] = balances.get(exp.paid_by, 0.0) + amt
            for share in exp.shares:
                if not share.is_settled:
                    balances[share.member_name] = balances.get(share.member_name, 0.0) - float(share.owed_amount or 0)
                else:
                    # Settled share reduces payer's net credit as well
                    balances[exp.paid_by] = balances.get(exp.paid_by, 0.0) - float(share.owed_amount or 0)

        data = {
            "id": self.id,
            "name": self.name,
            "members": members,
            "notes": self.notes or "",
            "total_spend": round(total_spend, 2),
            "balances": {k: round(v, 2) for k, v in balances.items()},
            "expense_count": len(self.expenses),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_expenses:
            data["expenses"] = [e.to_dict() for e in self.expenses]
        return data


class SplitExpense(db.Model):
    __tablename__ = "split_expenses"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("split_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(140), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    paid_by = db.Column(db.String(80), nullable=False)
    expense_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    shares = db.relationship(
        "SplitShare",
        backref="expense",
        cascade="all, delete-orphan",
        lazy=True,
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "group_id": self.group_id,
            "title": self.title,
            "amount": round(float(self.amount or 0), 2),
            "paid_by": self.paid_by,
            "expense_date": self.expense_date.isoformat() if self.expense_date else None,
            "shares": [s.to_dict() for s in self.shares],
        }


class SplitShare(db.Model):
    __tablename__ = "split_shares"

    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(db.Integer, db.ForeignKey("split_expenses.id", ondelete="CASCADE"), nullable=False, index=True)
    member_name = db.Column(db.String(80), nullable=False)
    owed_amount = db.Column(db.Float, nullable=False)
    is_settled = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "expense_id": self.expense_id,
            "member_name": self.member_name,
            "owed_amount": round(float(self.owed_amount or 0), 2),
            "is_settled": self.is_settled,
        }
