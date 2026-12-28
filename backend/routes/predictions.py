from datetime import date, timedelta
from flask import Blueprint, g, jsonify, request
from models.finance import RecurringPayment, Transaction
from services.forecast_service import generate_expense_forecast
from utils.auth_decorators import login_required

predictions_bp = Blueprint("predictions", __name__, url_prefix="/api/predictions")


@predictions_bp.get("")
@login_required
def get_predictions():
    forecast = generate_expense_forecast(g.current_user.id)
    return jsonify(forecast), 200


@predictions_bp.get("/cashflow-forecast")
@login_required
def get_cashflow_forecast():
    try:
        horizon_days = int(request.args.get("days", "90"))
    except ValueError:
        return jsonify({"error": "days must be an integer."}), 400
    if horizon_days < 30 or horizon_days > 180:
        return jsonify({"error": "days must be between 30 and 180."}), 400

    user_id = g.current_user.id
    today = date.today()
    txs = Transaction.query.filter_by(user_id=user_id).all()

    total_inc = sum(float(t.amount) for t in txs if t.type == "income")
    total_exp = sum(float(t.amount) for t in txs if t.type == "expense")
    current_balance = round(total_inc - total_exp, 2)

    lookback_start = today - timedelta(days=90)
    recent_txs = [t for t in txs if t.transaction_date >= lookback_start]
    daily_inc = sum(float(t.amount) for t in recent_txs if t.type == "income") / 90.0
    daily_exp = sum(float(t.amount) for t in recent_txs if t.type == "expense") / 90.0

    recurring = RecurringPayment.query.filter_by(user_id=user_id, is_active=True).all()
    monthly_recurring = 0.0
    for rp in recurring:
        amt = float(rp.amount)
        if rp.frequency == "weekly":
            monthly_recurring += amt * 4.33
        elif rp.frequency == "quarterly":
            monthly_recurring += amt / 3.0
        elif rp.frequency == "yearly":
            monthly_recurring += amt / 12.0
        else:
            monthly_recurring += amt
    daily_recurring = monthly_recurring / 30.0
    net_daily = daily_inc - max(daily_exp, daily_recurring)

    points = []
    running = current_balance
    step = 15
    for d in range(0, horizon_days + 1, step):
        proj_date = today + timedelta(days=d)
        running = round(current_balance + net_daily * d, 2)
        points.append({
            "day": d,
            "date": proj_date.isoformat(),
            "projected_balance": running,
        })

    runway_days = None
    if net_daily < 0 and current_balance > 0:
        runway_days = int(current_balance / abs(net_daily))

    return jsonify({
        "horizon_days": horizon_days,
        "current_balance": current_balance,
        "daily_avg_income": round(daily_inc, 2),
        "daily_avg_expense": round(max(daily_exp, daily_recurring), 2),
        "net_daily_cashflow": round(net_daily, 2),
        "runway_days": runway_days,
        "status": "surplus" if net_daily >= 0 else "deficit",
        "projection": points,
    }), 200
