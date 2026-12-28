from datetime import datetime, date, timezone
import hashlib
import json
from extensions import db
from models.finance import (
    Category,
    IncomeSource,
    Transaction,
    Budget,
    SavingsGoal,
    GoalContribution,
    RecurringPayment,
    Loan,
    LoanPayment,
)
from utils.validators import parse_iso_date


def export_user_backup(user) -> dict:
    categories = Category.query.filter_by(user_id=user.id).all()
    income_sources = IncomeSource.query.filter_by(user_id=user.id).all()
    transactions = Transaction.query.filter_by(user_id=user.id).all()
    budgets = Budget.query.filter_by(user_id=user.id).all()
    goals = SavingsGoal.query.filter_by(user_id=user.id).all()
    recurring = RecurringPayment.query.filter_by(user_id=user.id).all()
    loans = Loan.query.filter_by(user_id=user.id).all()

    payload = {
        "backup_version": "1.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profile": {
            "currency": user.currency,
            "date_format": user.date_format,
            "theme_preference": user.theme_preference,
        },
        "categories": [c.to_dict() for c in categories],
        "income_sources": [s.to_dict() for s in income_sources],
        "transactions": [t.to_dict() for t in transactions],
        "budgets": [
            {
                "category": b.category,
                "month": b.month,
                "year": b.year,
                "limit_amount": float(b.limit_amount),
                "notes": b.notes or "",
            }
            for b in budgets
        ],
        "savings_goals": [g.to_dict(include_contributions=True) for g in goals],
        "recurring_payments": [r.to_dict() for r in recurring],
        "loans": [l.to_dict(include_payments=True) for l in loans],
    }
    payload["checksum_sha256"] = compute_backup_checksum(payload)
    return payload


def compute_backup_checksum(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k != "checksum_sha256"}
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def verify_backup_integrity(payload: dict) -> tuple[bool, dict | str]:
    if not isinstance(payload, dict) or "backup_version" not in payload:
        return False, "Invalid backup file format. Missing 'backup_version'."
    expected = payload.get("checksum_sha256")
    computed = compute_backup_checksum(payload)
    if expected and expected != computed:
        return False, "Backup checksum mismatch: file may be corrupted or modified."
    return True, {
        "backup_version": payload.get("backup_version"),
        "checksum_present": bool(expected),
        "checksum_valid": True if not expected else (expected == computed),
        "counts": {
            "transactions": len(payload.get("transactions", [])),
            "budgets": len(payload.get("budgets", [])),
            "savings_goals": len(payload.get("savings_goals", [])),
            "recurring_payments": len(payload.get("recurring_payments", [])),
            "loans": len(payload.get("loans", [])),
        },
    }


def restore_user_backup(user, payload: dict) -> tuple[bool, str | dict]:
    ok, info = verify_backup_integrity(payload)
    if not ok:
        return False, str(info)

    try:
        # Clear existing user financial records cleanly before restoring
        GoalContribution.query.filter_by(user_id=user.id).delete()
        LoanPayment.query.filter_by(user_id=user.id).delete()
        Transaction.query.filter_by(user_id=user.id).delete()
        Budget.query.filter_by(user_id=user.id).delete()
        SavingsGoal.query.filter_by(user_id=user.id).delete()
        RecurringPayment.query.filter_by(user_id=user.id).delete()
        Loan.query.filter_by(user_id=user.id).delete()
        IncomeSource.query.filter_by(user_id=user.id).delete()
        Category.query.filter_by(user_id=user.id).delete()

        counts = {
            "categories": 0,
            "income_sources": 0,
            "transactions": 0,
            "budgets": 0,
            "savings_goals": 0,
            "recurring_payments": 0,
            "loans": 0,
        }

        for c in payload.get("categories", []):
            cat = Category(
                user_id=user.id,
                name=str(c["name"])[:80],
                type=c.get("type", "expense"),
                icon=c.get("icon", "tag"),
                color=c.get("color", "#10B981"),
                is_system=False,
            )
            cat.set_subcategories(c.get("subcategories", []))
            db.session.add(cat)
            counts["categories"] += 1

        for s in payload.get("income_sources", []):
            src = IncomeSource(
                user_id=user.id,
                name=str(s["name"])[:120],
                category=s.get("category", "Other"),
                expected_monthly_amount=float(s.get("expected_monthly_amount", 0)),
                pay_frequency=s.get("pay_frequency", "monthly"),
                notes=s.get("notes", ""),
                is_active=bool(s.get("is_active", True)),
            )
            db.session.add(src)
            counts["income_sources"] += 1

        for b in payload.get("budgets", []):
            db.session.add(
                Budget(
                    user_id=user.id,
                    category=str(b["category"])[:80],
                    month=int(b["month"]),
                    year=int(b["year"]),
                    limit_amount=float(b["limit_amount"]),
                    notes=b.get("notes", ""),
                )
            )
            counts["budgets"] += 1

        for g in payload.get("savings_goals", []):
            ok, dl = parse_iso_date(g.get("deadline")) if g.get("deadline") else (True, None)
            goal = SavingsGoal(
                user_id=user.id,
                title=str(g["title"])[:120],
                category=g.get("category", "General"),
                target_amount=float(g["target_amount"]),
                current_amount=float(g.get("current_amount", 0)),
                deadline=dl if ok else None,
                status=g.get("status", "active"),
                notes=g.get("notes", ""),
            )
            db.session.add(goal)
            db.session.flush()
            for contrib in g.get("contributions", []):
                ok_c, cd = parse_iso_date(contrib.get("contribution_date"))
                db.session.add(
                    GoalContribution(
                        goal_id=goal.id,
                        user_id=user.id,
                        amount=float(contrib["amount"]),
                        contribution_date=cd if ok_c else date.today(),
                        note=contrib.get("note", ""),
                    )
                )
            counts["savings_goals"] += 1

        for r in payload.get("recurring_payments", []):
            ok_n, nd = parse_iso_date(r.get("next_due_date"))
            ok_l, ld = parse_iso_date(r.get("last_paid_date")) if r.get("last_paid_date") else (True, None)
            db.session.add(
                RecurringPayment(
                    user_id=user.id,
                    title=str(r["title"])[:120],
                    payment_type=r.get("payment_type", "Custom"),
                    category=r.get("category", "Utilities"),
                    amount=float(r["amount"]),
                    frequency=r.get("frequency", "monthly"),
                    next_due_date=nd if ok_n else date.today(),
                    last_paid_date=ld if ok_l else None,
                    payment_method=r.get("payment_method", "Bank Transfer"),
                    reminder_days_before=int(r.get("reminder_days_before", 3)),
                    is_active=bool(r.get("is_active", True)),
                    notes=r.get("notes", ""),
                )
            )
            counts["recurring_payments"] += 1

        for l in payload.get("loans", []):
            ok_s, sd = parse_iso_date(l.get("start_date"))
            ok_nd, nd = parse_iso_date(l.get("next_due_date")) if l.get("next_due_date") else (True, None)
            loan = Loan(
                user_id=user.id,
                name=str(l["name"])[:120],
                lender=l.get("lender", ""),
                principal_amount=float(l["principal_amount"]),
                interest_rate=float(l["interest_rate"]),
                tenure_months=int(l["tenure_months"]),
                emi_amount=float(l["emi_amount"]),
                remaining_balance=float(l["remaining_balance"]),
                start_date=sd if ok_s else date.today(),
                next_due_date=nd if ok_nd else None,
                status=l.get("status", "active"),
                notes=l.get("notes", ""),
            )
            db.session.add(loan)
            db.session.flush()
            for p in l.get("payments", []):
                ok_p, pd = parse_iso_date(p.get("payment_date"))
                db.session.add(
                    LoanPayment(
                        loan_id=loan.id,
                        user_id=user.id,
                        payment_date=pd if ok_p else date.today(),
                        amount=float(p["amount"]),
                        principal_component=float(p["principal_component"]),
                        interest_component=float(p["interest_component"]),
                        remaining_after=float(p["remaining_after"]),
                        note=p.get("note", ""),
                    )
                )
            counts["loans"] += 1

        for tx in payload.get("transactions", []):
            ok_t, td = parse_iso_date(tx.get("transaction_date"))
            db.session.add(
                Transaction(
                    user_id=user.id,
                    type=tx["type"],
                    category=str(tx["category"])[:80],
                    subcategory=str(tx.get("subcategory", ""))[:80],
                    amount=float(tx["amount"]),
                    transaction_date=td if ok_t else date.today(),
                    payment_method=tx.get("payment_method", "Bank Transfer"),
                    description=str(tx.get("description", ""))[:255],
                )
            )
            counts["transactions"] += 1

        db.session.commit()
        return True, counts
    except Exception as exc:
        db.session.rollback()
        return False, f"Failed to restore backup: {str(exc)}"
