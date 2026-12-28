from flask import Blueprint, g, jsonify, request
from services.merchant_service import compute_merchant_analytics
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date

merchants_bp = Blueprint("merchants", __name__, url_prefix="/api/merchants")


@merchants_bp.get("")
@login_required
def get_merchant_analytics():
    start_date = None
    end_date = None

    start_raw = request.args.get("start_date", "").strip()
    if start_raw:
        ok_s, sd_or_err = parse_iso_date(start_raw, "Start date")
        if not ok_s:
            return jsonify({"error": sd_or_err}), 400
        start_date = sd_or_err

    end_raw = request.args.get("end_date", "").strip()
    if end_raw:
        ok_e, ed_or_err = parse_iso_date(end_raw, "End date")
        if not ok_e:
            return jsonify({"error": ed_or_err}), 400
        end_date = ed_or_err

    if start_date and end_date and start_date > end_date:
        return jsonify({"error": "Start date cannot be after end date."}), 400

    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    result = compute_merchant_analytics(
        g.current_user.id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        search=search,
    )
    return jsonify(result), 200
