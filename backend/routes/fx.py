from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.fx import ExchangeRate, FxLedgerEntry
from utils.auth_decorators import login_required
from utils.validators import SUPPORTED_CURRENCIES, parse_iso_date, parse_positive_amount

fx_bp = Blueprint("fx", __name__, url_prefix="/api/fx")

# Reference rates relative to 1 USD (users can override any pair in DB)
DEFAULT_USD_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "INR": 84.50,
    "CAD": 1.39,
    "AUD": 1.54,
    "JPY": 153.20,
}


def _resolve_rate(user_id: int, from_curr: str, to_curr: str) -> float:
    if from_curr == to_curr:
        return 1.0
    direct = ExchangeRate.query.filter_by(
        user_id=user_id, base_currency=from_curr, quote_currency=to_curr
    ).first()
    if direct:
        return float(direct.rate)
    inverse = ExchangeRate.query.filter_by(
        user_id=user_id, base_currency=to_curr, quote_currency=from_curr
    ).first()
    if inverse and float(inverse.rate) > 0:
        return round(1.0 / float(inverse.rate), 6)

    usd_from = DEFAULT_USD_RATES.get(from_curr, 1.0)
    usd_to = DEFAULT_USD_RATES.get(to_curr, 1.0)
    return round(usd_to / usd_from, 6)


@fx_bp.get("")
@login_required
def get_fx_overview():
    user_id = g.current_user.id
    custom_rates = ExchangeRate.query.filter_by(user_id=user_id).order_by(ExchangeRate.base_currency.asc()).all()
    entries = FxLedgerEntry.query.filter_by(user_id=user_id).order_by(FxLedgerEntry.entry_date.desc(), FxLedgerEntry.id.desc()).all()

    return jsonify({
        "supported_currencies": sorted(SUPPORTED_CURRENCIES),
        "default_usd_rates": DEFAULT_USD_RATES,
        "custom_rates": [r.to_dict() for r in custom_rates],
        "entries": [e.to_dict() for e in entries],
        "total_converted_entries": len(entries),
    }), 200


@fx_bp.put("/rates")
@login_required
def upsert_exchange_rate():
    data = request.get_json(silent=True) or {}
    base_c = str(data.get("base_currency", "")).strip().upper()
    quote_c = str(data.get("quote_currency", "")).strip().upper()
    if base_c not in SUPPORTED_CURRENCIES or quote_c not in SUPPORTED_CURRENCIES or base_c == quote_c:
        return jsonify({"error": "Select two distinct supported currencies."}), 400

    ok_r, rate_or_err = parse_positive_amount(data.get("rate"), "Exchange rate")
    if not ok_r:
        return jsonify({"error": rate_or_err}), 400

    existing = ExchangeRate.query.filter_by(
        user_id=g.current_user.id, base_currency=base_c, quote_currency=quote_c
    ).first()
    if existing:
        existing.rate = rate_or_err
        record = existing
    else:
        record = ExchangeRate(
            user_id=g.current_user.id,
            base_currency=base_c,
            quote_currency=quote_c,
            rate=rate_or_err,
        )
        db.session.add(record)
    db.session.commit()
    return jsonify({"rate": record.to_dict()}), 200


@fx_bp.post("/convert")
@login_required
def convert_and_record():
    data = request.get_json(silent=True) or {}
    from_c = str(data.get("from_currency", "")).strip().upper()
    to_c = str(data.get("to_currency", "")).strip().upper()
    if from_c not in SUPPORTED_CURRENCIES or to_c not in SUPPORTED_CURRENCIES:
        return jsonify({"error": "Unsupported currency selected."}), 400

    ok_amt, amt_or_err = parse_positive_amount(data.get("from_amount"), "Amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    rate = _resolve_rate(g.current_user.id, from_c, to_c)
    if data.get("custom_rate"):
        ok_cr, cr_err = parse_positive_amount(data.get("custom_rate"), "Custom rate")
        if not ok_cr:
            return jsonify({"error": cr_err}), 400
        rate = cr_err

    to_amount = round(amt_or_err * rate, 2)
    entry_date = date.today()
    if data.get("entry_date"):
        ok_d, d_err = parse_iso_date(data.get("entry_date"), "Entry date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        entry_date = d_err

    if data.get("save_to_ledger", True):
        entry = FxLedgerEntry(
            user_id=g.current_user.id,
            from_currency=from_c,
            to_currency=to_c,
            from_amount=amt_or_err,
            rate_used=rate,
            to_amount=to_amount,
            entry_date=entry_date,
            note=str(data.get("note", "")).strip()[:255],
        )
        db.session.add(entry)
        db.session.commit()
        return jsonify({"entry": entry.to_dict(), "rate_used": rate, "to_amount": to_amount}), 201

    return jsonify({"rate_used": rate, "to_amount": to_amount}), 200


@fx_bp.delete("/entries/<int:entry_id>")
@login_required
def delete_fx_entry(entry_id: int):
    entry = FxLedgerEntry.query.filter_by(id=entry_id, user_id=g.current_user.id).first()
    if not entry:
        return jsonify({"error": "FX ledger entry not found."}), 404
    db.session.delete(entry)
    db.session.commit()
    return jsonify({"message": "FX ledger entry deleted."}), 200
