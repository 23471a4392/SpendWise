from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import Loan, LoanPayment, Transaction
from services.finance_calc import add_months, calculate_emi, calculate_payment_split
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date, parse_non_negative_amount, parse_positive_amount

debts_bp = Blueprint("debts", __name__, url_prefix="/api/debts")


@debts_bp.get("")
@login_required
def list_loans():
    loans = Loan.query.filter_by(user_id=g.current_user.id).order_by(Loan.status.asc(), Loan.created_at.desc()).all()
    items = [loan.to_dict(include_payments=True) for loan in loans]

    total_principal = round(sum(i["principal_amount"] for i in items), 2)
    total_outstanding = round(sum(i["remaining_balance"] for i in items), 2)
    total_repaid = round(sum(i["repaid_principal"] for i in items), 2)
    monthly_emi_obligation = round(
        sum(i["emi_amount"] for i in items if i["status"] == "active"), 2
    )
    overall_repayment_pct = (
        round((total_repaid / total_principal) * 100, 1) if total_principal > 0 else 0.0
    )

    return jsonify({
        "loans": items,
        "summary": {
            "total_principal": total_principal,
            "total_outstanding": total_outstanding,
            "total_repaid": total_repaid,
            "monthly_emi_obligation": monthly_emi_obligation,
            "overall_repayment_pct": overall_repayment_pct,
            "active_loans": sum(1 for i in items if i["status"] == "active"),
        },
    }), 200


@debts_bp.post("")
@login_required
def create_loan():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 120:
        return jsonify({"error": "Loan name is required (max 120 characters)."}), 400

    ok_p, principal_or_err = parse_positive_amount(data.get("principal_amount"), "Principal amount")
    if not ok_p:
        return jsonify({"error": principal_or_err}), 400

    ok_r, rate_or_err = parse_non_negative_amount(data.get("interest_rate", 0), "Interest rate")
    if not ok_r or rate_or_err > 100:
        return jsonify({"error": "Interest rate must be between 0 and 100."}), 400

    try:
        tenure = int(data.get("tenure_months", 12))
        if tenure < 1 or tenure > 600:
            return jsonify({"error": "Tenure must be between 1 and 600 months."}), 400
    except (TypeError, ValueError):
        return jsonify({"error": "Tenure must be a valid integer number of months."}), 400

    ok_sd, start_date = parse_iso_date(data.get("start_date") or date.today().isoformat(), "Start date")
    if not ok_sd:
        return jsonify({"error": start_date}), 400

    # Calculate EMI if not explicitly provided
    raw_emi = data.get("emi_amount")
    if raw_emi not in (None, "", 0, "0"):
        ok_emi, emi_or_err = parse_positive_amount(raw_emi, "EMI amount")
        if not ok_emi:
            return jsonify({"error": emi_or_err}), 400
        emi_amount = emi_or_err
    else:
        emi_amount = calculate_emi(principal_or_err, rate_or_err, tenure)

    raw_rem = data.get("remaining_balance")
    if raw_rem not in (None, ""):
        ok_rem, rem_or_err = parse_non_negative_amount(raw_rem, "Remaining balance")
        if not ok_rem:
            return jsonify({"error": rem_or_err}), 400
        remaining_balance = rem_or_err
    else:
        remaining_balance = principal_or_err

    next_due = add_months(start_date, 1)
    if data.get("next_due_date"):
        ok_nd, nd_or_err = parse_iso_date(data.get("next_due_date"), "Next due date")
        if not ok_nd:
            return jsonify({"error": nd_or_err}), 400
        next_due = nd_or_err

    status = "paid_off" if remaining_balance <= 0 else "active"
    loan = Loan(
        user_id=g.current_user.id,
        name=name,
        lender=str(data.get("lender", "")).strip()[:120],
        principal_amount=principal_or_err,
        interest_rate=rate_or_err,
        tenure_months=tenure,
        emi_amount=emi_amount,
        remaining_balance=remaining_balance,
        start_date=start_date,
        next_due_date=next_due,
        status=status,
        notes=str(data.get("notes", "")).strip()[:255],
    )
    db.session.add(loan)
    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"loan": loan.to_dict(include_payments=True)}), 201


@debts_bp.put("/<int:loan_id>")
@login_required
def update_loan(loan_id: int):
    loan = Loan.query.filter_by(id=loan_id, user_id=g.current_user.id).first()
    if not loan:
        return jsonify({"error": "Loan not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data.get("name", "")).strip()
        if not name or len(name) > 120:
            return jsonify({"error": "Loan name is required (max 120 characters)."}), 400
        loan.name = name
    if "lender" in data:
        loan.lender = str(data.get("lender", "")).strip()[:120]
    if "emi_amount" in data:
        ok_emi, emi_err = parse_positive_amount(data.get("emi_amount"), "EMI amount")
        if not ok_emi:
            return jsonify({"error": emi_err}), 400
        loan.emi_amount = emi_err
    if "interest_rate" in data:
        ok_r, r_err = parse_non_negative_amount(data.get("interest_rate"), "Interest rate")
        if not ok_r or r_err > 100:
            return jsonify({"error": "Interest rate must be between 0 and 100."}), 400
        loan.interest_rate = r_err
    if "remaining_balance" in data:
        ok_rem, rem_err = parse_non_negative_amount(data.get("remaining_balance"), "Remaining balance")
        if not ok_rem:
            return jsonify({"error": rem_err}), 400
        loan.remaining_balance = rem_err
        loan.status = "paid_off" if rem_err <= 0 else "active"
    if "next_due_date" in data and data.get("next_due_date"):
        ok_nd, nd_err = parse_iso_date(data.get("next_due_date"), "Next due date")
        if not ok_nd:
            return jsonify({"error": nd_err}), 400
        loan.next_due_date = nd_err
    if "notes" in data:
        loan.notes = str(data.get("notes", "")).strip()[:255]

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"loan": loan.to_dict(include_payments=True)}), 200


@debts_bp.delete("/<int:loan_id>")
@login_required
def delete_loan(loan_id: int):
    loan = Loan.query.filter_by(id=loan_id, user_id=g.current_user.id).first()
    if not loan:
        return jsonify({"error": "Loan not found."}), 404
    db.session.delete(loan)
    db.session.commit()
    return jsonify({"message": "Loan deleted."}), 200


@debts_bp.post("/<int:loan_id>/pay")
@login_required
def record_loan_payment(loan_id: int):
    loan = Loan.query.filter_by(id=loan_id, user_id=g.current_user.id).first()
    if not loan:
        return jsonify({"error": "Loan not found."}), 404
    if loan.remaining_balance <= 0:
        return jsonify({"error": "This loan is already paid off."}), 400

    data = request.get_json(silent=True) or {}
    ok_amt, amt_or_err = parse_positive_amount(data.get("amount", loan.emi_amount), "Payment amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    payment_date = date.today()
    if data.get("payment_date"):
        ok_pd, pd_err = parse_iso_date(data.get("payment_date"), "Payment date")
        if not ok_pd:
            return jsonify({"error": pd_err}), 400
        payment_date = pd_err

    interest_comp, principal_comp, new_balance = calculate_payment_split(
        float(loan.remaining_balance), float(loan.interest_rate), amt_or_err
    )

    payment = LoanPayment(
        loan_id=loan.id,
        user_id=g.current_user.id,
        payment_date=payment_date,
        amount=amt_or_err,
        principal_component=principal_comp,
        interest_component=interest_comp,
        remaining_after=new_balance,
        note=str(data.get("note", "")).strip()[:255],
    )
    loan.remaining_balance = new_balance
    if new_balance <= 0:
        loan.status = "paid_off"
        loan.next_due_date = None
    elif loan.next_due_date:
        loan.next_due_date = add_months(loan.next_due_date, 1)

    db.session.add(payment)

    if data.get("record_expense", True):
        db.session.add(
            Transaction(
                user_id=g.current_user.id,
                type="expense",
                category="Debt & EMI",
                subcategory="Loan EMI",
                amount=amt_or_err,
                transaction_date=payment_date,
                payment_method=str(data.get("payment_method", "Bank Transfer")).strip()[:50] or "Bank Transfer",
                description=f"EMI Payment: {loan.name}",
                loan_id=loan.id,
            )
        )

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"loan": loan.to_dict(include_payments=True), "payment": payment.to_dict()}), 201


@debts_bp.get("/metrics")
@login_required
def get_debt_metrics():
    user_id = g.current_user.id
    active = Loan.query.filter_by(user_id=user_id, status="active").all()
    total_remaining = sum(float(l.remaining_balance) for l in active)
    total_emi = sum(float(l.emi_amount) for l in active)
    weighted_apr = (
        sum(float(l.remaining_balance) * float(l.interest_rate) for l in active) / total_remaining
        if total_remaining > 0
        else 0.0
    )

    inc_txs = Transaction.query.filter_by(user_id=user_id, type="income").all()
    months = {t.transaction_date.strftime("%Y-%m") for t in inc_txs}
    avg_monthly_income = (sum(float(t.amount) for t in inc_txs) / len(months)) if months else 0.0
    dti_pct = (total_emi / avg_monthly_income) * 100 if avg_monthly_income > 0 else 0.0

    return jsonify({
        "active_loan_count": len(active),
        "total_remaining_debt": round(total_remaining, 2),
        "total_monthly_emi": round(total_emi, 2),
        "weighted_avg_apr": round(weighted_apr, 2),
        "avg_monthly_income": round(avg_monthly_income, 2),
        "debt_to_income_pct": round(dti_pct, 1),
    }), 200
