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


@expenses_bp.get("/top-payees")
@login_required
def top_expense_payees():
    try:
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        return jsonify({"error": "limit must be an integer."}), 400
    limit = max(1, min(50, limit))

    txs = Transaction.query.filter_by(user_id=g.current_user.id, type="expense").all()
    buckets = defaultdict(lambda: {"label": "", "total": 0.0, "count": 0, "categories": set()})
    for tx in txs:
        raw = (tx.description or tx.category).strip()
        key = raw.lower()
        if not buckets[key]["label"]:
            buckets[key]["label"] = raw
        buckets[key]["total"] += float(tx.amount)
        buckets[key]["count"] += 1
        buckets[key]["categories"].add(tx.category)

    ranked = []
    for info in sorted(buckets.values(), key=lambda x: x["total"], reverse=True)[:limit]:
        tot = round(info["total"], 2)
        cnt = info["count"]
        ranked.append({
            "payee": info["label"],
            "total_spent": tot,
            "transaction_count": cnt,
            "average_charge": round(tot / cnt, 2) if cnt > 0 else 0.0,
            "categories": sorted(info["categories"]),
        })

    return jsonify({"payees": ranked, "count": len(ranked)}), 200
