import json
from extensions import db
from models.user import utcnow


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = db.Column(db.String(80), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # 'income' | 'expense'
    subcategories = db.Column(db.Text, nullable=False, default="[]")
    icon = db.Column(db.String(40), nullable=False, default="tag")
    color = db.Column(db.String(20), nullable=False, default="#10B981")
    is_system = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def get_subcategories(self) -> list:
        try:
            data = json.loads(self.subcategories or "[]")
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def set_subcategories(self, items: list) -> None:
        cleaned = [str(item).strip() for item in (items or []) if str(item).strip()]
        self.subcategories = json.dumps(list(dict.fromkeys(cleaned)))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "type": self.type,
            "subcategories": self.get_subcategories(),
            "icon": self.icon,
            "color": self.color,
            "is_system": self.is_system,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class IncomeSource(db.Model):
    __tablename__ = "income_sources"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(40), nullable=False)  # Salary, Freelancing, Business, Investments, Other
    expected_monthly_amount = db.Column(db.Float, nullable=False, default=0.0)
    pay_frequency = db.Column(db.String(20), nullable=False, default="monthly")
    notes = db.Column(db.Text, default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "category": self.category,
            "expected_monthly_amount": round(float(self.expected_monthly_amount or 0), 2),
            "pay_frequency": self.pay_frequency,
            "notes": self.notes or "",
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = db.Column(db.String(20), nullable=False, index=True)  # 'income' | 'expense'
    category = db.Column(db.String(80), nullable=False, index=True)
    subcategory = db.Column(db.String(80), nullable=False, default="")
    amount = db.Column(db.Float, nullable=False)
    transaction_date = db.Column(db.Date, nullable=False, index=True)
    payment_method = db.Column(db.String(50), nullable=False, default="Bank Transfer")
    description = db.Column(db.String(255), nullable=False, default="")
    income_source_id = db.Column(db.Integer, db.ForeignKey("income_sources.id", ondelete="SET NULL"), nullable=True)
    recurring_payment_id = db.Column(db.Integer, db.ForeignKey("recurring_payments.id", ondelete="SET NULL"), nullable=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loans.id", ondelete="SET NULL"), nullable=True)
    receipt_filename = db.Column(db.String(255), nullable=True)
    receipt_original_name = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "type": self.type,
            "category": self.category,
            "subcategory": self.subcategory or "",
            "amount": round(float(self.amount or 0), 2),
            "transaction_date": self.transaction_date.isoformat() if self.transaction_date else None,
            "payment_method": self.payment_method,
            "description": self.description or "",
            "income_source_id": self.income_source_id,
            "recurring_payment_id": self.recurring_payment_id,
            "loan_id": self.loan_id,
            "receipt_filename": self.receipt_filename,
            "receipt_original_name": self.receipt_original_name,
            "has_receipt": bool(self.receipt_filename),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Budget(db.Model):
    __tablename__ = "budgets"
    __table_args__ = (
        db.UniqueConstraint("user_id", "category", "month", "year", name="uq_user_category_month_year"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    limit_amount = db.Column(db.Float, nullable=False)
    alert_75_sent = db.Column(db.Boolean, nullable=False, default=False)
    alert_90_sent = db.Column(db.Boolean, nullable=False, default=False)
    alert_100_sent = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self, spent_amount: float = 0.0) -> dict:
        limit_val = round(float(self.limit_amount or 0), 2)
        spent_val = round(float(spent_amount or 0), 2)
        remaining = round(limit_val - spent_val, 2)
        utilization = round((spent_val / limit_val) * 100, 1) if limit_val > 0 else 0.0
        status = "healthy"
        if utilization >= 100:
            status = "exceeded"
        elif utilization >= 90:
            status = "critical"
        elif utilization >= 75:
            status = "warning"
        return {
            "id": self.id,
            "user_id": self.user_id,
            "category": self.category,
            "month": self.month,
            "year": self.year,
            "limit_amount": limit_val,
            "spent_amount": spent_val,
            "remaining_amount": remaining,
            "utilization_pct": utilization,
            "status": status,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SavingsGoal(db.Model):
    __tablename__ = "savings_goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(60), nullable=False, default="General")
    target_amount = db.Column(db.Float, nullable=False)
    current_amount = db.Column(db.Float, nullable=False, default=0.0)
    deadline = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="active")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    contributions = db.relationship(
        "GoalContribution",
        backref="goal",
        cascade="all, delete-orphan",
        order_by="GoalContribution.contribution_date.desc()",
        lazy=True,
    )

    def to_dict(self, include_contributions: bool = False) -> dict:
        target = round(float(self.target_amount or 0), 2)
        current = round(float(self.current_amount or 0), 2)
        pct = round(min(100.0, (current / target) * 100), 1) if target > 0 else 0.0
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "category": self.category,
            "target_amount": target,
            "current_amount": current,
            "remaining_amount": round(max(0.0, target - current), 2),
            "progress_pct": pct,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "status": self.status,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_contributions:
            data["contributions"] = [c.to_dict() for c in self.contributions]
        return data


class GoalContribution(db.Model):
    __tablename__ = "goal_contributions"

    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("savings_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    contribution_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "goal_id": self.goal_id,
            "amount": round(float(self.amount or 0), 2),
            "contribution_date": self.contribution_date.isoformat() if self.contribution_date else None,
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class RecurringPayment(db.Model):
    __tablename__ = "recurring_payments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    payment_type = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    frequency = db.Column(db.String(20), nullable=False, default="monthly")
    next_due_date = db.Column(db.Date, nullable=False, index=True)
    last_paid_date = db.Column(db.Date, nullable=True)
    payment_method = db.Column(db.String(50), nullable=False, default="Bank Transfer")
    reminder_days_before = db.Column(db.Integer, nullable=False, default=3)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "payment_type": self.payment_type,
            "category": self.category,
            "amount": round(float(self.amount or 0), 2),
            "frequency": self.frequency,
            "next_due_date": self.next_due_date.isoformat() if self.next_due_date else None,
            "last_paid_date": self.last_paid_date.isoformat() if self.last_paid_date else None,
            "payment_method": self.payment_method,
            "reminder_days_before": self.reminder_days_before,
            "is_active": self.is_active,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Loan(db.Model):
    __tablename__ = "loans"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    lender = db.Column(db.String(120), nullable=False, default="")
    principal_amount = db.Column(db.Float, nullable=False)
    interest_rate = db.Column(db.Float, nullable=False)
    tenure_months = db.Column(db.Integer, nullable=False)
    emi_amount = db.Column(db.Float, nullable=False)
    remaining_balance = db.Column(db.Float, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    next_due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="active")
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    payments = db.relationship(
        "LoanPayment",
        backref="loan",
        cascade="all, delete-orphan",
        order_by="LoanPayment.payment_date.desc()",
        lazy=True,
    )

    def to_dict(self, include_payments: bool = False) -> dict:
        principal = round(float(self.principal_amount or 0), 2)
        remaining = round(float(self.remaining_balance or 0), 2)
        repaid_principal = round(max(0.0, principal - remaining), 2)
        repayment_pct = round((repaid_principal / principal) * 100, 1) if principal > 0 else 0.0
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "lender": self.lender or "",
            "principal_amount": principal,
            "interest_rate": round(float(self.interest_rate or 0), 2),
            "tenure_months": self.tenure_months,
            "emi_amount": round(float(self.emi_amount or 0), 2),
            "remaining_balance": remaining,
            "repaid_principal": repaid_principal,
            "repayment_pct": repayment_pct,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "next_due_date": self.next_due_date.isoformat() if self.next_due_date else None,
            "status": self.status,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_payments:
            data["payments"] = [p.to_dict() for p in self.payments]
        return data


class LoanPayment(db.Model):
    __tablename__ = "loan_payments"

    id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loans.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    payment_date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    principal_component = db.Column(db.Float, nullable=False)
    interest_component = db.Column(db.Float, nullable=False)
    remaining_after = db.Column(db.Float, nullable=False)
    note = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "loan_id": self.loan_id,
            "payment_date": self.payment_date.isoformat() if self.payment_date else None,
            "amount": round(float(self.amount or 0), 2),
            "principal_component": round(float(self.principal_component or 0), 2),
            "interest_component": round(float(self.interest_component or 0), 2),
            "remaining_after": round(float(self.remaining_after or 0), 2),
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CategorizationRule(db.Model):
    __tablename__ = "categorization_rules"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    keyword = db.Column(db.String(120), nullable=False)
    match_field = db.Column(db.String(30), nullable=False, default="description")
    tx_type = db.Column(db.String(20), nullable=False, default="expense")
    target_category = db.Column(db.String(80), nullable=False)
    target_subcategory = db.Column(db.String(80), nullable=False, default="")
    priority = db.Column(db.Integer, nullable=False, default=10)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "keyword": self.keyword,
            "match_field": self.match_field,
            "tx_type": self.tx_type,
            "target_category": self.target_category,
            "target_subcategory": self.target_subcategory,
            "priority": self.priority,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
