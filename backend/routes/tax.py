from datetime import date
from flask import Blueprint, g, jsonify, request
from services.tax_service import estimate_annual_tax
from utils.auth_decorators import login_required

tax_bp = Blueprint("tax", __name__, url_prefix="/api/tax")


@tax_bp.get("/estimate")
@login_required
def get_tax_estimate():
    try:
        year = int(request.args.get("year", date.today().year))
        if not (2000 <= year <= 2100):
            return jsonify({"error": "Tax year must be between 2000 and 2100."}), 400
    except ValueError:
        return jsonify({"error": "Invalid tax year."}), 400

    filing_status = str(request.args.get("filing_status", "single")).strip().lower()
    result = estimate_annual_tax(g.current_user.id, year=year, filing_status=filing_status)
    return jsonify(result), 200
