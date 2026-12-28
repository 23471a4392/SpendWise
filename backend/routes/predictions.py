from collections import defaultdict
from datetime import date
from flask import Blueprint, g, jsonify, request
from models.finance import Transaction
from services.finance_calc import add_months
from services.forecast_service import generate_expense_forecast
from utils.auth_decorators import login_required

predictions_bp = Blueprint("predictions", __name__, url_prefix="/api/predictions")


@predictions_bp.get("")
@login_required
def get_predictions():
    forecast = generate_expense_forecast(g.current_user.id)
    return jsonify(forecast), 200


@predictions_bp.get("/category-trends")
@login_required
def get_category_trends():
    try:
        months = int(request.args.get("months", "4"))
    except ValueError:
        return jsonify({"error": "months must be an integer."}), 400
    if months < 2 or months > 12:
        return jsonify({"error": "months must be between 2 and 12."}), 400

    today = date.today()
    start_m = add_months(today.replace(day=1), -(months - 1))
    ym_order = [add_months(start_m, i).strftime("%Y-%m") for i in range(months)]
    ym_idx = {ym: i for i, ym in enumerate(ym_order)}

    txs = Transaction.query.filter(
        Transaction.user_id == g.current_user.id,
        Transaction.type == "expense",
        Transaction.transaction_date >= start_m,
    ).all()

    cat_series = defaultdict(lambda: [0.0] * months)
    for tx in txs:
        ym = tx.transaction_date.strftime("%Y-%m")
        if ym in ym_idx:
            cat_series[tx.category][ym_idx[ym]] += float(tx.amount)

    n = float(months)
    mean_x = (n - 1.0) / 2.0
    denom = sum((i - mean_x) ** 2 for i in range(months)) or 1.0

    results = []
    for cat, vals in cat_series.items():
        mean_y = sum(vals) / n
        slope = sum((i - mean_x) * (vals[i] - mean_y) for i in range(months)) / denom
        if slope > 1.0:
            direction = "rising"
        elif slope < -1.0:
            direction = "falling"
        else:
            direction = "stable"
        results.append({
            "category": cat,
            "monthly_values": [round(v, 2) for v in vals],
            "monthly_slope": round(slope, 2),
            "direction": direction,
        })

    results.sort(key=lambda r: abs(r["monthly_slope"]), reverse=True)
    return jsonify({
        "months": months,
        "periods": ym_order,
        "categories": results,
    }), 200
