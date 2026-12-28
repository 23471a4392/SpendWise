from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.account import AccountTransfer, FinancialAccount
from utils.auth_decorators import login_required
from utils.validators import SUPPORTED_CURRENCIES, parse_iso_date, parse_non_negative_amount, parse_positive_amount

accounts_bp = Blueprint("accounts", __name__, url_prefix="/api/accounts")

ACCOUNT_TYPES = {"Checking", "Savings", "Credit Card", "Cash Wallet", "Brokerage"}


@accounts_bp.get("")
@login_required
def list_accounts():
    user_id = g.current_user.id
    accounts = FinancialAccount.query.filter_by(user_id=user_id).order_by(FinancialAccount.created_at.desc()).all()
    transfers = AccountTransfer.query.filter_by(user_id=user_id).order_by(AccountTransfer.transfer_date.desc(), AccountTransfer.id.desc()).limit(20).all()

    total_cash = round(
        sum(float(a.balance) for a in accounts if a.is_active and a.account_type in {"Checking", "Savings", "Cash Wallet"}),
        2,
    )
    total_credit_debt = round(
        sum(abs(float(a.balance)) for a in accounts if a.is_active and a.account_type == "Credit Card"),
        2,
    )
    return jsonify({
        "accounts": [a.to_dict() for a in accounts],
        "transfers": [t.to_dict() for t in transfers],
        "summary": {
            "total_accounts": len(accounts),
            "active_accounts": sum(1 for a in accounts if a.is_active),
            "total_liquid_cash": total_cash,
            "total_credit_card_balance": total_credit_debt,
        },
    }), 200


@accounts_bp.post("")
@login_required
def create_account():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 120:
        return jsonify({"error": "Account name is required (max 120 characters)."}), 400

    acct_type = str(data.get("account_type", "Checking")).strip()
    if acct_type not in ACCOUNT_TYPES:
        acct_type = "Checking"

    try:
        balance = round(float(data.get("balance", 0.0)), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "Balance must be a valid number."}), 400

    ok_lim, lim_or_err = parse_non_negative_amount(data.get("credit_limit", 0.0), "Credit limit")
    if not ok_lim:
        return jsonify({"error": lim_or_err}), 400

    curr = str(data.get("currency", g.current_user.currency)).strip().upper()
    if curr not in SUPPORTED_CURRENCIES:
        curr = g.current_user.currency

    acct = FinancialAccount(
        user_id=g.current_user.id,
        name=name,
        account_type=acct_type,
        institution=str(data.get("institution", "")).strip()[:120],
        last4=str(data.get("last4", "")).strip()[:4],
        balance=balance,
        credit_limit=lim_or_err,
        currency=curr,
        is_active=bool(data.get("is_active", True)),
    )
    db.session.add(acct)
    db.session.commit()
    return jsonify({"account": acct.to_dict()}), 201


@accounts_bp.put("/<int:acct_id>")
@login_required
def update_account(acct_id: int):
    acct = FinancialAccount.query.filter_by(id=acct_id, user_id=g.current_user.id).first()
    if not acct:
        return jsonify({"error": "Account not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and str(data["name"]).strip():
        acct.name = str(data["name"]).strip()[:120]
    if "institution" in data:
        acct.institution = str(data["institution"]).strip()[:120]
    if "balance" in data:
        try:
            acct.balance = round(float(data["balance"]), 2)
        except (TypeError, ValueError):
            return jsonify({"error": "Balance must be a valid number."}), 400
    if "credit_limit" in data:
        ok_lim, lim_err = parse_non_negative_amount(data["credit_limit"], "Credit limit")
        if not ok_lim:
            return jsonify({"error": lim_err}), 400
        acct.credit_limit = lim_err
    if "is_active" in data:
        acct.is_active = bool(data["is_active"])

    db.session.commit()
    return jsonify({"account": acct.to_dict()}), 200


@accounts_bp.delete("/<int:acct_id>")
@login_required
def delete_account(acct_id: int):
    acct = FinancialAccount.query.filter_by(id=acct_id, user_id=g.current_user.id).first()
    if not acct:
        return jsonify({"error": "Account not found."}), 404
    db.session.delete(acct)
    db.session.commit()
    return jsonify({"message": "Account deleted."}), 200


@accounts_bp.post("/transfer")
@login_required
def transfer_between_accounts():
    data = request.get_json(silent=True) or {}
    try:
        from_id = int(data.get("from_account_id"))
        to_id = int(data.get("to_account_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid source and destination accounts are required."}), 400

    if from_id == to_id:
        return jsonify({"error": "Source and destination accounts must be different."}), 400

    from_acct = FinancialAccount.query.filter_by(id=from_id, user_id=g.current_user.id).first()
    to_acct = FinancialAccount.query.filter_by(id=to_id, user_id=g.current_user.id).first()
    if not from_acct or not to_acct:
        return jsonify({"error": "Account not found."}), 404

    ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Transfer amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    t_date = date.today()
    if data.get("transfer_date"):
        ok_d, d_err = parse_iso_date(data.get("transfer_date"), "Transfer date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        t_date = d_err

    from_acct.balance = round(float(from_acct.balance) - amt_or_err, 2)
    to_acct.balance = round(float(to_acct.balance) + amt_or_err, 2)

    transfer = AccountTransfer(
        user_id=g.current_user.id,
        from_account_id=from_acct.id,
        to_account_id=to_acct.id,
        amount=amt_or_err,
        transfer_date=t_date,
        note=str(data.get("note", "")).strip()[:255],
    )
    db.session.add(transfer)
    db.session.commit()
    return jsonify({"transfer": transfer.to_dict(), "from_account": from_acct.to_dict(), "to_account": to_acct.to_dict()}), 201
