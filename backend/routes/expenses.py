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


@expenses_bp.get("/mom-delta")
@login_required
def expense_category_mom_delta():
    today = date.today()
    try:
        month = int(request.args.get("month", today.month))
        year = int(request.args.get("year", today.year))
    except ValueError:
        return jsonify({"error": "Invalid month or year."}), 400
    prev_m = 12 if month == 1 else month - 1
    prev_y = year - 1 if month == 1 else year

    txs = Transaction.query.filter_by(user_id=g.current_user.id, type="expense").all()
    cur_map = defaultdict(float)
    prev_map = defaultdict(float)
    for tx in txs:
        if tx.transaction_date.year == year and tx.transaction_date.month == month:
            cur_map[tx.category] += float(tx.amount)
        elif tx.transaction_date.year == prev_y and tx.transaction_date.month == prev_m:
            prev_map[tx.category] += float(tx.amount)

    rows = []
    for cat in sorted(set(cur_map.keys()) | set(prev_map.keys())):
        c_val = round(cur_map.get(cat, 0.0), 2)
        p_val = round(prev_map.get(cat, 0.0), 2)
        diff = round(c_val - p_val, 2)
        pct = round((diff / p_val) * 100, 1) if p_val > 0 else (100.0 if c_val > 0 else 0.0)
        rows.append({"category": cat, "current": c_val, "previous": p_val, "diff": diff, "change_pct": pct})
    rows.sort(key=lambda r: abs(r["diff"]), reverse=True)
    return jsonify({"month": month, "year": year, "previous": f"{prev_y}-{prev_m:02d}", "categories": rows}), 200
