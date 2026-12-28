from collections import defaultdict
from datetime import date, timedelta
from flask import Blueprint, Response, g, jsonify, request
from models.finance import Budget, Transaction
from services.finance_calc import add_months, get_month_category_spending
from services.report_service import generate_analytics_pdf, generate_transactions_csv
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _get_date_range_and_granularity():
    today = date.today()
    granularity = request.args.get("granularity", "monthly").strip().lower()
    if granularity not in {"daily", "weekly", "monthly", "annual"}:
        granularity = "monthly"

    default_starts = {
        "daily": today - timedelta(days=29),
        "weekly": today - timedelta(weeks=11),
        "monthly": add_months(today.replace(day=1), -11),
        "annual": date(today.year - 4, 1, 1),
    }

    start_raw = request.args.get("start_date", "").strip()
    end_raw = request.args.get("end_date", "").strip()

    if start_raw:
        ok_s, start_d = parse_iso_date(start_raw, "Start date")
        if not ok_s:
            return None, None, granularity, start_d
    else:
        start_d = default_starts[granularity]

    if end_raw:
        ok_e, end_d = parse_iso_date(end_raw, "End date")
        if not ok_e:
            return None, None, granularity, end_d
    else:
        end_d = today

    return start_d, end_d, granularity, None


def _bucket_key(tx_date: date, granularity: str) -> str:
    if granularity == "daily":
        return tx_date.isoformat()
    if granularity == "weekly":
        iso_year, iso_week, _ = tx_date.isocalendar()
        return f"{iso_year}-W{iso_week:02d}"
    if granularity == "annual":
        return str(tx_date.year)
    return tx_date.strftime("%Y-%m")


def _compute_analytics_payload(user, start_d: date, end_d: date, granularity: str):
    txs = (
        Transaction.query.filter(
            Transaction.user_id == user.id,
            Transaction.transaction_date >= start_d,
            Transaction.transaction_date <= end_d,
        )
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .all()
    )

    total_income = round(sum(float(t.amount) for t in txs if t.type == "income"), 2)
    total_expense = round(sum(float(t.amount) for t in txs if t.type == "expense"), 2)
    net_savings = round(total_income - total_expense, 2)
    savings_rate = round((net_savings / total_income) * 100, 1) if total_income > 0 else 0.0

    buckets = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    cat_expenses = defaultdict(float)
    cat_incomes = defaultdict(float)

    for tx in txs:
        key = _bucket_key(tx.transaction_date, granularity)
        amt = float(tx.amount)
        buckets[key][tx.type] += amt
        if tx.type == "expense":
            cat_expenses[tx.category] += amt
        else:
            cat_incomes[tx.category] += amt

    trend_series = []
    for key in sorted(buckets.keys()):
        inc = round(buckets[key]["income"], 2)
        exp = round(buckets[key]["expense"], 2)
        trend_series.append({
            "period": key,
            "income": inc,
            "expense": exp,
            "savings": round(inc - exp, 2),
        })

    # Category comparison: current period vs immediate preceding period of same length
    span_days = max(1, (end_d - start_d).days + 1)
    prev_end = start_d - timedelta(days=1)
    prev_start = prev_end - timedelta(days=span_days - 1)
    prev_txs = Transaction.query.filter(
        Transaction.user_id == user.id,
        Transaction.type == "expense",
        Transaction.transaction_date >= prev_start,
        Transaction.transaction_date <= prev_end,
    ).all()
    prev_cat_expenses = defaultdict(float)
    for tx in prev_txs:
        prev_cat_expenses[tx.category] += float(tx.amount)

    all_cats = set(cat_expenses.keys()) | set(prev_cat_expenses.keys())
    category_comparison = []
    for cat in all_cats:
        curr_val = round(cat_expenses.get(cat, 0.0), 2)
        prev_val = round(prev_cat_expenses.get(cat, 0.0), 2)
        change_pct = (
            round(((curr_val - prev_val) / prev_val) * 100, 1)
            if prev_val > 0
            else (100.0 if curr_val > 0 else 0.0)
        )
        share_pct = round((curr_val / total_expense) * 100, 1) if total_expense > 0 else 0.0
        category_comparison.append({
            "category": cat,
            "amount": curr_val,
            "previous_amount": prev_val,
            "change_pct": change_pct,
            "share_pct": share_pct,
        })
    category_comparison.sort(key=lambda x: x["amount"], reverse=True)

    # Budget performance for end_d month/year
    budgets = Budget.query.filter_by(user_id=user.id, month=end_d.month, year=end_d.year).all()
    month_spending = get_month_category_spending(user.id, end_d.month, end_d.year)
    budget_performance = [b.to_dict(spent_amount=month_spending.get(b.category, 0.0)) for b in budgets]

    payload = {
        "granularity": granularity,
        "start_date": start_d.isoformat(),
        "end_date": end_d.isoformat(),
        "summary": {
            "total_income": total_income,
            "total_expense": total_expense,
            "net_savings": net_savings,
            "savings_rate": savings_rate,
            "transaction_count": len(txs),
        },
        "trend_series": trend_series,
        "category_comparison": category_comparison,
        "income_categories": [
            {"category": k, "amount": round(v, 2)}
            for k, v in sorted(cat_incomes.items(), key=lambda x: x[1], reverse=True)
        ],
        "budget_performance": budget_performance,
    }
    return payload, txs


@analytics_bp.get("")
@login_required
def get_analytics():
    start_d, end_d, granularity, err = _get_date_range_and_granularity()
    if err:
        return jsonify({"error": err}), 400
    payload, _ = _compute_analytics_payload(g.current_user, start_d, end_d, granularity)
    return jsonify(payload), 200


@analytics_bp.get("/export/csv")
@login_required
def export_csv():
    start_d, end_d, granularity, err = _get_date_range_and_granularity()
    if err:
        return jsonify({"error": err}), 400
    _, txs = _compute_analytics_payload(g.current_user, start_d, end_d, granularity)
    csv_content = generate_transactions_csv(txs, currency=g.current_user.currency)
    filename = f"spendwise_report_{start_d.isoformat()}_to_{end_d.isoformat()}.csv"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@analytics_bp.get("/export/pdf")
@login_required
def export_pdf():
    start_d, end_d, granularity, err = _get_date_range_and_granularity()
    if err:
        return jsonify({"error": err}), 400
    payload, txs = _compute_analytics_payload(g.current_user, start_d, end_d, granularity)
    pdf_bytes = generate_analytics_pdf(
        user_name=g.current_user.full_name,
        currency=g.current_user.currency,
        period_label=f"{start_d.isoformat()} to {end_d.isoformat()} ({granularity.capitalize()})",
        summary=payload["summary"],
        category_rows=payload["category_comparison"],
        budget_rows=payload["budget_performance"],
        transactions=txs,
    )
    filename = f"spendwise_report_{start_d.isoformat()}_to_{end_d.isoformat()}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _summarize_period(user_id: int, start_d: date, end_d: date) -> dict:
    txs = Transaction.query.filter(
        Transaction.user_id == user_id,
        Transaction.transaction_date >= start_d,
        Transaction.transaction_date <= end_d,
    ).all()
    income = round(sum(float(t.amount) for t in txs if t.type == "income"), 2)
    expense = round(sum(float(t.amount) for t in txs if t.type == "expense"), 2)
    net = round(income - expense, 2)
    savings_rate = round((net / income) * 100, 1) if income > 0 else 0.0
    categories = defaultdict(float)
    for t in txs:
        if t.type == "expense":
            categories[t.category] += float(t.amount)
    return {
        "start_date": start_d.isoformat(),
        "end_date": end_d.isoformat(),
        "income": income,
        "expense": expense,
        "net_savings": net,
        "savings_rate": savings_rate,
        "transaction_count": len(txs),
        "categories": {k: round(v, 2) for k, v in categories.items()},
    }


@analytics_bp.get("/compare")
@login_required
def compare_periods():
    today = date.today()
    cur_start = today.replace(day=1)
    prev_end = cur_start - timedelta(days=1)
    prev_start = prev_end.replace(day=1)

    def _parse_or_default(param_name: str, default_val: date):
        raw = request.args.get(param_name, "").strip()
        if not raw:
            return default_val, None
        ok, parsed = parse_iso_date(raw, param_name)
        if not ok:
            return None, parsed
        return parsed, None

    a_start, err = _parse_or_default("period_a_start", cur_start)
    if err:
        return jsonify({"error": err}), 400
    a_end, err = _parse_or_default("period_a_end", today)
    if err:
        return jsonify({"error": err}), 400
    b_start, err = _parse_or_default("period_b_start", prev_start)
    if err:
        return jsonify({"error": err}), 400
    b_end, err = _parse_or_default("period_b_end", prev_end)
    if err:
        return jsonify({"error": err}), 400

    if a_start > a_end or b_start > b_end:
        return jsonify({"error": "Start date must be on or before end date for both periods."}), 400

    period_a = _summarize_period(g.current_user.id, a_start, a_end)
    period_b = _summarize_period(g.current_user.id, b_start, b_end)

    def _pct_delta(curr: float, prev: float) -> float:
        if prev > 0:
            return round(((curr - prev) / prev) * 100, 1)
        return 100.0 if curr > 0 else 0.0

    deltas = {
        "income_diff": round(period_a["income"] - period_b["income"], 2),
        "income_pct": _pct_delta(period_a["income"], period_b["income"]),
        "expense_diff": round(period_a["expense"] - period_b["expense"], 2),
        "expense_pct": _pct_delta(period_a["expense"], period_b["expense"]),
        "net_savings_diff": round(period_a["net_savings"] - period_b["net_savings"], 2),
        "savings_rate_diff": round(period_a["savings_rate"] - period_b["savings_rate"], 1),
    }

    all_cats = sorted(set(period_a["categories"].keys()) | set(period_b["categories"].keys()))
    category_breakdown = []
    for cat in all_cats:
        val_a = period_a["categories"].get(cat, 0.0)
        val_b = period_b["categories"].get(cat, 0.0)
        category_breakdown.append({
            "category": cat,
            "period_a": val_a,
            "period_b": val_b,
            "diff": round(val_a - val_b, 2),
            "change_pct": _pct_delta(val_a, val_b),
        })
    category_breakdown.sort(key=lambda r: abs(r["diff"]), reverse=True)

    return jsonify({
        "period_a": period_a,
        "period_b": period_b,
        "deltas": deltas,
        "category_breakdown": category_breakdown,
    }), 200
