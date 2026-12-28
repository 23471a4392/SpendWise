from collections import defaultdict
from datetime import date, timedelta
import math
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


@expenses_bp.get("/anomalies")
@login_required
def get_spending_anomalies():
    try:
        months = int(request.args.get("months", "3"))
        z_thresh = float(request.args.get("z_threshold", "1.5"))
    except ValueError:
        return jsonify({"error": "Invalid months or z_threshold parameter."}), 400
    if months < 1 or months > 24 or z_thresh <= 0:
        return jsonify({"error": "months must be 1-24 and z_threshold must be positive."}), 400

    cutoff = date.today() - timedelta(days=months * 31)
    txs = Transaction.query.filter(
        Transaction.user_id == g.current_user.id,
        Transaction.type == "expense",
        Transaction.transaction_date >= cutoff,
    ).all()

    by_cat = defaultdict(list)
    for t in txs:
        by_cat[t.category].append(t)

    anomalies = []
    for cat, items in by_cat.items():
        if len(items) < 3:
            continue
        amounts = [float(i.amount) for i in items]
        mean = sum(amounts) / len(amounts)
        variance = sum((a - mean) ** 2 for a in amounts) / len(amounts)
        std = math.sqrt(variance)

        for item in items:
            amt = float(item.amount)
            z_score = ((amt - mean) / std) if std > 0 else (amt / mean if mean > 0 else 0.0)
            is_outlier = (std > 0 and z_score >= z_thresh) or (std == 0 and mean > 0 and amt >= 2.5 * mean)
            if is_outlier:
                anomalies.append({
                    "transaction_id": item.id,
                    "category": cat,
                    "description": item.description or cat,
                    "amount": round(amt, 2),
                    "category_mean": round(mean, 2),
                    "z_score": round(z_score, 2),
                    "date": item.transaction_date.isoformat(),
                })

    anomalies.sort(key=lambda x: x["z_score"], reverse=True)
    return jsonify({
        "lookback_months": months,
        "z_threshold": z_thresh,
        "anomalies": anomalies,
        "summary": {
            "total_flagged": len(anomalies),
            "flagged_amount": round(sum(a["amount"] for a in anomalies), 2),
        },
    }), 200
