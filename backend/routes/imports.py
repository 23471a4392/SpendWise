from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import Transaction
from services.auth_service import log_audit
from services.import_service import parse_csv_statement
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date, parse_positive_amount

imports_bp = Blueprint("imports", __name__, url_prefix="/api/imports")


@imports_bp.post("/preview")
@login_required
def preview_csv_import():
    csv_text = ""
    default_method = "Bank Transfer"

    if request.files and "file" in request.files:
        file_storage = request.files["file"]
        raw = file_storage.read()
        try:
            csv_text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            csv_text = raw.decode("latin-1", errors="replace")
        default_method = str(request.form.get("payment_method", "Bank Transfer")).strip() or "Bank Transfer"
    else:
        data = request.get_json(silent=True) or {}
        csv_text = str(data.get("csv_text", ""))
        default_method = str(data.get("payment_method", "Bank Transfer")).strip() or "Bank Transfer"

    if not csv_text.strip():
        return jsonify({"error": "CSV file or content is required."}), 400

    try:
        result = parse_csv_statement(g.current_user.id, csv_text, default_payment_method=default_method)
        return jsonify(result), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@imports_bp.post("/commit")
@login_required
def commit_csv_import():
    data = request.get_json(silent=True) or {}
    rows = data.get("rows", [])
    skip_duplicates = bool(data.get("skip_duplicates", True))

    if not isinstance(rows, list) or not rows:
        return jsonify({"error": "At least one parsed row is required to import."}), 400
    if len(rows) > 500:
        return jsonify({"error": "Maximum 500 rows can be imported in a single batch."}), 400

    imported = 0
    skipped_dups = 0

    for row in rows:
        if skip_duplicates and row.get("is_duplicate"):
            skipped_dups += 1
            continue

        tx_type = str(row.get("type", "")).strip().lower()
        if tx_type not in ("income", "expense"):
            return jsonify({"error": f"Invalid transaction type '{tx_type}'."}), 400

        ok_amt, amt_or_err = parse_positive_amount(row.get("amount"), "Amount")
        if not ok_amt:
            return jsonify({"error": amt_or_err}), 400

        ok_date, date_or_err = parse_iso_date(row.get("transaction_date"), "Transaction date")
        if not ok_date:
            return jsonify({"error": date_or_err}), 400

        tx = Transaction(
            user_id=g.current_user.id,
            type=tx_type,
            category=str(row.get("category", "Miscellaneous")).strip()[:80] or "Miscellaneous",
            subcategory=str(row.get("subcategory", "")).strip()[:80],
            amount=amt_or_err,
            transaction_date=date_or_err,
            payment_method=str(row.get("payment_method", "Bank Transfer")).strip()[:50] or "Bank Transfer",
            description=str(row.get("description", "")).strip()[:255],
        )
        db.session.add(tx)
        imported += 1

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    log_audit(g.current_user.id, "import_csv", f"Imported {imported} transactions ({skipped_dups} duplicates skipped)")

    return jsonify({
        "imported_count": imported,
        "skipped_duplicates": skipped_dups,
    }), 201
