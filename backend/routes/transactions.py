import os
import uuid
from flask import Blueprint, current_app, g, jsonify, request, send_from_directory
from sqlalchemy import asc, desc, func, or_
from werkzeug.utils import secure_filename
from extensions import db
from models.finance import IncomeSource, Transaction
from services.auth_service import log_audit
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date, parse_positive_amount

transactions_bp = Blueprint("transactions", __name__, url_prefix="/api/transactions")


def _allowed_receipt(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_RECEIPT_EXTENSIONS"]


def _save_receipt_file(file_storage) -> tuple[str | None, str | None, str | None]:
    if not file_storage or not file_storage.filename:
        return None, None, None
    original = secure_filename(file_storage.filename)
    if not _allowed_receipt(original):
        return None, None, "Receipt must be a PNG, JPG, JPEG, WEBP, or PDF file."
    ext = original.rsplit(".", 1)[1].lower()
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    file_storage.save(os.path.join(upload_dir, stored_name))
    return stored_name, original, None


def _remove_receipt_file(filename: str | None) -> None:
    if not filename:
        return
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass


def _extract_payload() -> dict:
    if request.content_type and "multipart/form-data" in request.content_type:
        return request.form.to_dict()
    return request.get_json(silent=True) or {}


@transactions_bp.get("")
@login_required
def list_transactions():
    user_id = g.current_user.id
    query = Transaction.query.filter_by(user_id=user_id)

    tx_type = request.args.get("type", "").strip().lower()
    if tx_type in ("income", "expense"):
        query = query.filter(Transaction.type == tx_type)

    category = request.args.get("category", "").strip()
    if category:
        query = query.filter(Transaction.category == category)

    payment_method = request.args.get("payment_method", "").strip()
    if payment_method:
        query = query.filter(Transaction.payment_method == payment_method)

    start_date_raw = request.args.get("start_date", "").strip()
    if start_date_raw:
        ok, sd = parse_iso_date(start_date_raw, "Start date")
        if not ok:
            return jsonify({"error": sd}), 400
        query = query.filter(Transaction.transaction_date >= sd)

    end_date_raw = request.args.get("end_date", "").strip()
    if end_date_raw:
        ok, ed = parse_iso_date(end_date_raw, "End date")
        if not ok:
            return jsonify({"error": ed}), 400
        query = query.filter(Transaction.transaction_date <= ed)

    search = request.args.get("search", "").strip()
    if search:
        like_pat = f"%{search}%"
        query = query.filter(
            or_(
                Transaction.category.ilike(like_pat),
                Transaction.subcategory.ilike(like_pat),
                Transaction.description.ilike(like_pat),
                Transaction.payment_method.ilike(like_pat),
            )
        )

    # Filtered totals before pagination
    all_filtered = query.all()
    filtered_income = round(sum(float(t.amount) for t in all_filtered if t.type == "income"), 2)
    filtered_expense = round(sum(float(t.amount) for t in all_filtered if t.type == "expense"), 2)

    sort_by = request.args.get("sort_by", "date").strip().lower()
    sort_dir = request.args.get("sort_dir", "desc").strip().lower()
    sort_col = {
        "date": Transaction.transaction_date,
        "amount": Transaction.amount,
        "category": Transaction.category,
    }.get(sort_by, Transaction.transaction_date)
    order_fn = asc if sort_dir == "asc" else desc
    query = query.order_by(order_fn(sort_col), desc(Transaction.id))

    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1
    try:
        per_page = min(100, max(1, int(request.args.get("per_page", 15))))
    except ValueError:
        per_page = 15

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [t.to_dict() for t in pagination.items],
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
        "summary": {
            "filtered_income": filtered_income,
            "filtered_expense": filtered_expense,
            "filtered_net": round(filtered_income - filtered_expense, 2),
        },
    }), 200


@transactions_bp.post("")
@login_required
def create_transaction():
    data = _extract_payload()
    tx_type = str(data.get("type", "")).strip().lower()
    if tx_type not in ("income", "expense"):
        return jsonify({"error": "Transaction type must be 'income' or 'expense'."}), 400

    category = str(data.get("category", "")).strip()
    if not category or len(category) > 80:
        return jsonify({"error": "Category is required (max 80 characters)."}), 400

    subcategory = str(data.get("subcategory", "")).strip()[:80]
    ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    ok_date, date_or_err = parse_iso_date(data.get("transaction_date"), "Transaction date")
    if not ok_date:
        return jsonify({"error": date_or_err}), 400

    payment_method = str(data.get("payment_method", "Bank Transfer")).strip() or "Bank Transfer"
    description = str(data.get("description", "")).strip()[:255]

    income_source_id = data.get("income_source_id")
    if income_source_id:
        try:
            income_source_id = int(income_source_id)
            src = IncomeSource.query.filter_by(id=income_source_id, user_id=g.current_user.id).first()
            if not src:
                return jsonify({"error": "Selected income source not found."}), 404
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid income source id."}), 400
    else:
        income_source_id = None

    receipt_file = request.files.get("receipt") if request.files else None
    stored_name, original_name, file_err = _save_receipt_file(receipt_file)
    if file_err:
        return jsonify({"error": file_err}), 400

    tx = Transaction(
        user_id=g.current_user.id,
        type=tx_type,
        category=category,
        subcategory=subcategory,
        amount=amt_or_err,
        transaction_date=date_or_err,
        payment_method=payment_method[:50],
        description=description,
        income_source_id=income_source_id,
        receipt_filename=stored_name,
        receipt_original_name=original_name,
    )
    db.session.add(tx)
    db.session.commit()
    sync_user_notifications(g.current_user.id)
    log_audit(g.current_user.id, "create_transaction", f"{tx.type} {tx.category} {tx.amount}")
    return jsonify({"transaction": tx.to_dict()}), 201


@transactions_bp.put("/<int:tx_id>")
@login_required
def update_transaction(tx_id: int):
    tx = Transaction.query.filter_by(id=tx_id, user_id=g.current_user.id).first()
    if not tx:
        return jsonify({"error": "Transaction not found."}), 404

    data = _extract_payload()
    if "type" in data:
        tx_type = str(data.get("type", "")).strip().lower()
        if tx_type not in ("income", "expense"):
            return jsonify({"error": "Transaction type must be 'income' or 'expense'."}), 400
        tx.type = tx_type

    if "category" in data:
        cat = str(data.get("category", "")).strip()
        if not cat or len(cat) > 80:
            return jsonify({"error": "Category is required (max 80 characters)."}), 400
        tx.category = cat

    if "subcategory" in data:
        tx.subcategory = str(data.get("subcategory", "")).strip()[:80]

    if "amount" in data:
        ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Amount")
        if not ok_amt:
            return jsonify({"error": amt_or_err}), 400
        tx.amount = amt_or_err

    if "transaction_date" in data:
        ok_date, date_or_err = parse_iso_date(data.get("transaction_date"), "Transaction date")
        if not ok_date:
            return jsonify({"error": date_or_err}), 400
        tx.transaction_date = date_or_err

    if "payment_method" in data:
        pm = str(data.get("payment_method", "")).strip()
        if pm:
            tx.payment_method = pm[:50]

    if "description" in data:
        tx.description = str(data.get("description", "")).strip()[:255]

    if "income_source_id" in data:
        sid = data.get("income_source_id")
        if sid:
            src = IncomeSource.query.filter_by(id=int(sid), user_id=g.current_user.id).first()
            if not src:
                return jsonify({"error": "Selected income source not found."}), 404
            tx.income_source_id = src.id
        else:
            tx.income_source_id = None

    if str(data.get("remove_receipt", "")).lower() == "true":
        _remove_receipt_file(tx.receipt_filename)
        tx.receipt_filename = None
        tx.receipt_original_name = None

    receipt_file = request.files.get("receipt") if request.files else None
    if receipt_file and receipt_file.filename:
        stored_name, original_name, file_err = _save_receipt_file(receipt_file)
        if file_err:
            return jsonify({"error": file_err}), 400
        _remove_receipt_file(tx.receipt_filename)
        tx.receipt_filename = stored_name
        tx.receipt_original_name = original_name

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    log_audit(g.current_user.id, "update_transaction", f"Updated transaction #{tx.id}")
    return jsonify({"transaction": tx.to_dict()}), 200


@transactions_bp.delete("/<int:tx_id>")
@login_required
def delete_transaction(tx_id: int):
    tx = Transaction.query.filter_by(id=tx_id, user_id=g.current_user.id).first()
    if not tx:
        return jsonify({"error": "Transaction not found."}), 404

    _remove_receipt_file(tx.receipt_filename)
    db.session.delete(tx)
    db.session.commit()
    log_audit(g.current_user.id, "delete_transaction", f"Deleted transaction #{tx_id}")
    return jsonify({"message": "Transaction deleted."}), 200


@transactions_bp.get("/<int:tx_id>/receipt")
@login_required
def get_receipt(tx_id: int):
    tx = Transaction.query.filter_by(id=tx_id, user_id=g.current_user.id).first()
    if not tx or not tx.receipt_filename:
        return jsonify({"error": "Receipt not found."}), 404

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    if not os.path.isfile(os.path.join(upload_dir, tx.receipt_filename)):
        return jsonify({"error": "Receipt file missing from storage."}), 404
    return send_from_directory(
        upload_dir,
        tx.receipt_filename,
        as_attachment=False,
        download_name=tx.receipt_original_name or tx.receipt_filename,
    )


@transactions_bp.post("/bulk-update")
@login_required
def bulk_update_transactions():
    data = request.get_json(silent=True) or {}
    ids = data.get("ids", [])
    if not isinstance(ids, list) or not ids:
        return jsonify({"error": "Select at least one transaction ID."}), 400

    category = str(data.get("category", "")).strip()[:80]
    payment_method = str(data.get("payment_method", "")).strip()[:50]
    if not category and not payment_method:
        return jsonify({"error": "Provide a category or payment method to update."}), 400

    clean_ids = [int(i) for i in ids if str(i).isdigit()]
    txs = Transaction.query.filter(
        Transaction.user_id == g.current_user.id,
        Transaction.id.in_(clean_ids),
    ).all()

    for tx in txs:
        if category:
            tx.category = category
        if payment_method:
            tx.payment_method = payment_method

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    log_audit(g.current_user.id, "bulk_update_transactions", f"Updated {len(txs)} transactions")
    return jsonify({"updated_count": len(txs)}), 200


@transactions_bp.post("/bulk-delete")
@login_required
def bulk_delete_transactions():
    data = request.get_json(silent=True) or {}
    ids = data.get("ids", [])
    if not isinstance(ids, list) or not ids:
        return jsonify({"error": "Select at least one transaction ID."}), 400

    clean_ids = [int(i) for i in ids if str(i).isdigit()]
    txs = Transaction.query.filter(
        Transaction.user_id == g.current_user.id,
        Transaction.id.in_(clean_ids),
    ).all()

    for tx in txs:
        _remove_receipt_file(tx.receipt_filename)
        db.session.delete(tx)

    db.session.commit()
    log_audit(g.current_user.id, "bulk_delete_transactions", f"Deleted {len(txs)} transactions")
    return jsonify({"deleted_count": len(txs)}), 200
