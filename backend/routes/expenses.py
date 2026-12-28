from collections import defaultdict
from datetime import date
from flask import Blueprint, g, jsonify, request
from models.finance import Transaction
from services.forecast_service import detect_unusual_expenses
from utils.auth_decorators import login_required

expenses_bp = Blueprint("expenses", __name__, url_prefix="/api/expenses")


@expenses_bp.get("/summary")
@login_required
def expense_summary():
    user_id = g.current_user.id
    today = date.today()
    month = int(request.args.get("month", today.month))
    year = int(request.args.get("year", today.year))

    all_expenses = (
        Transaction.query.filter_by(user_id=user_id, type="expense")
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .all()
    )

    month_expenses = [
        t for t in all_expenses
        if t.transaction_date.month == month and t.transaction_date.year == year
    ]

    by_category = defaultdict(lambda: {"amount": 0.0, "count": 0, "subcategories": defaultdict(float)})
    by_method = defaultdict(float)
    daily_totals = defaultdict(float)

    for tx in month_expenses:
        amt = float(tx.amount)
        by_category[tx.category]["amount"] += amt
        by_category[tx.category]["count"] += 1
        if tx.subcategory:
            by_category[tx.category]["subcategories"][tx.subcategory] += amt
        by_method[tx.payment_method] += amt
        daily_totals[tx.transaction_date.isoformat()] += amt

    month_total = round(sum(float(t.amount) for t in month_expenses), 2)
    all_time_total = round(sum(float(t.amount) for t in all_expenses), 2)

    category_analysis = []
    for cat, info in sorted(by_category.items(), key=lambda x: x[1]["amount"], reverse=True):
        amt = round(info["amount"], 2)
        share = round((amt / month_total) * 100, 1) if month_total > 0 else 0.0
        subs = [
            {"name": sk, "amount": round(sv, 2)}
            for sk, sv in sorted(info["subcategories"].items(), key=lambda x: x[1], reverse=True)
        ]
        category_analysis.append({
            "category": cat,
            "amount": amt,
            "count": info["count"],
            "share_pct": share,
            "subcategories": subs,
        })

    payment_methods = [
        {"method": m, "amount": round(v, 2)}
        for m, v in sorted(by_method.items(), key=lambda x: x[1], reverse=True)
    ]

    daily_series = [
        {"date": d, "amount": round(v, 2)}
        for d, v in sorted(daily_totals.items())
    ]

    unusual = detect_unusual_expenses(all_expenses)

    return jsonify({
        "month": month,
        "year": year,
        "month_total": month_total,
        "all_time_total": all_time_total,
        "month_count": len(month_expenses),
        "daily_average": round(month_total / max(1, len(daily_totals)), 2) if daily_totals else 0.0,
        "category_analysis": category_analysis,
        "payment_methods": payment_methods,
        "daily_series": daily_series,
        "unusual_expenses": unusual,
        "recent_expenses": [t.to_dict() for t in month_expenses[:30]],
    }), 200


@expenses_bp.get("/heatmap")
@login_required
def expense_heatmap():
    today = date.today()
    try:
        year = int(request.args.get("year", today.year))
    except ValueError:
        return jsonify({"error": "Invalid year parameter."}), 400
    if not (2000 <= year <= 2100):
        return jsonify({"error": "Year must be between 2000 and 2100."}), 400

    txs = Transaction.query.filter(
        Transaction.user_id == g.current_user.id,
        Transaction.type == "expense",
        Transaction.transaction_date >= date(year, 1, 1),
        Transaction.transaction_date <= date(year, 12, 31),
    ).all()

    by_day = defaultdict(float)
    for tx in txs:
        by_day[tx.transaction_date.isoformat()] += float(tx.amount)

    max_amt = max(by_day.values(), default=0.0)
    days = []
    for iso in sorted(by_day.keys()):
        amt = round(by_day[iso], 2)
        if max_amt <= 0 or amt <= 0:
            level = 0
        else:
            ratio = amt / max_amt
            level = 4 if ratio >= 0.75 else (3 if ratio >= 0.5 else (2 if ratio >= 0.25 else 1))
        days.append({"date": iso, "amount": amt, "intensity": level})

    return jsonify({
        "year": year,
        "max_daily_spend": round(max_amt, 2),
        "active_days": len(days),
        "days": days,
    }), 200
