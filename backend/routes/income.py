from collections import defaultdict
from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import IncomeSource, Transaction
from services.finance_calc import add_months
from utils.auth_decorators import login_required
from utils.validators import INCOME_CATEGORIES, parse_non_negative_amount

income_bp = Blueprint("income", __name__, url_prefix="/api/income")


@income_bp.get("/summary")
@login_required
def income_summary():
    user_id = g.current_user.id
    today = date.today()
    sources = IncomeSource.query.filter_by(user_id=user_id).order_by(IncomeSource.created_at.desc()).all()
    income_txs = (
        Transaction.query.filter_by(user_id=user_id, type="income")
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .all()
    )

    by_category = defaultdict(float)
    monthly_map = defaultdict(lambda: defaultdict(float))
    total_income = 0.0
    this_month_income = 0.0
    last_month_date = add_months(today.replace(day=1), -1)
    last_month_income = 0.0

    for tx in income_txs:
        amt = float(tx.amount)
        total_income += amt
        by_category[tx.category] += amt
        ym = tx.transaction_date.strftime("%Y-%m")
        monthly_map[ym][tx.category] += amt
        if tx.transaction_date.year == today.year and tx.transaction_date.month == today.month:
            this_month_income += amt
        elif tx.transaction_date.year == last_month_date.year and tx.transaction_date.month == last_month_date.month:
            last_month_income += amt

    # Build 6-month comparison table
    six_months_ago = add_months(today.replace(day=1), -5)
    monthly_comparison = []
    for i in range(6):
        m_dt = add_months(six_months_ago, i)
        ym = m_dt.strftime("%Y-%m")
        cats = monthly_map.get(ym, {})
        monthly_comparison.append({
            "month": ym,
            "label": m_dt.strftime("%b %Y"),
            "total": round(sum(cats.values()), 2),
            "Salary": round(cats.get("Salary", 0.0), 2),
            "Freelancing": round(cats.get("Freelancing", 0.0), 2),
            "Business": round(cats.get("Business", 0.0), 2),
            "Investments": round(cats.get("Investments", 0.0), 2),
            "Other": round(sum(v for k, v in cats.items() if k not in {"Salary", "Freelancing", "Business", "Investments"}), 2),
        })

    mom_change_pct = (
        round(((this_month_income - last_month_income) / last_month_income) * 100, 1)
        if last_month_income > 0
        else (100.0 if this_month_income > 0 else 0.0)
    )

    category_breakdown = [
        {"category": k, "amount": round(v, 2)}
        for k, v in sorted(by_category.items(), key=lambda x: x[1], reverse=True)
    ]

    expected_monthly_total = round(
        sum(float(s.expected_monthly_amount) for s in sources if s.is_active), 2
    )

    return jsonify({
        "sources": [s.to_dict() for s in sources],
        "transactions": [t.to_dict() for t in income_txs],
        "total_income": round(total_income, 2),
        "this_month_income": round(this_month_income, 2),
        "last_month_income": round(last_month_income, 2),
        "mom_change_pct": mom_change_pct,
        "expected_monthly_total": expected_monthly_total,
        "category_breakdown": category_breakdown,
        "monthly_comparison": monthly_comparison,
    }), 200


@income_bp.post("/sources")
@login_required
def create_income_source():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 120:
        return jsonify({"error": "Source name is required (max 120 characters)."}), 400

    category = str(data.get("category", "Salary")).strip()
    if category not in INCOME_CATEGORIES:
        category = "Other"

    ok_amt, amt_or_err = parse_non_negative_amount(data.get("expected_monthly_amount", 0), "Expected monthly amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    pay_frequency = str(data.get("pay_frequency", "monthly")).strip().lower()
    if pay_frequency not in {"weekly", "biweekly", "monthly", "quarterly", "irregular"}:
        pay_frequency = "monthly"

    src = IncomeSource(
        user_id=g.current_user.id,
        name=name,
        category=category,
        expected_monthly_amount=amt_or_err,
        pay_frequency=pay_frequency,
        notes=str(data.get("notes", "")).strip(),
        is_active=bool(data.get("is_active", True)),
    )
    db.session.add(src)
    db.session.commit()
    return jsonify({"source": src.to_dict()}), 201


@income_bp.put("/sources/<int:source_id>")
@login_required
def update_income_source(source_id: int):
    src = IncomeSource.query.filter_by(id=source_id, user_id=g.current_user.id).first()
    if not src:
        return jsonify({"error": "Income source not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data.get("name", "")).strip()
        if not name or len(name) > 120:
            return jsonify({"error": "Source name is required (max 120 characters)."}), 400
        src.name = name

    if "category" in data:
        cat = str(data.get("category", "")).strip()
        src.category = cat if cat in INCOME_CATEGORIES else "Other"

    if "expected_monthly_amount" in data:
        ok_amt, amt_or_err = parse_non_negative_amount(data.get("expected_monthly_amount"), "Expected monthly amount")
        if not ok_amt:
            return jsonify({"error": amt_or_err}), 400
        src.expected_monthly_amount = amt_or_err

    if "pay_frequency" in data:
        src.pay_frequency = str(data.get("pay_frequency", "monthly")).strip().lower()
    if "notes" in data:
        src.notes = str(data.get("notes", "")).strip()
    if "is_active" in data:
        src.is_active = bool(data.get("is_active"))

    db.session.commit()
    return jsonify({"source": src.to_dict()}), 200


@income_bp.delete("/sources/<int:source_id>")
@login_required
def delete_income_source(source_id: int):
    src = IncomeSource.query.filter_by(id=source_id, user_id=g.current_user.id).first()
    if not src:
        return jsonify({"error": "Income source not found."}), 404
    db.session.delete(src)
    db.session.commit()
    return jsonify({"message": "Income source deleted."}), 200


@income_bp.get("/stability")
@login_required
def income_stability_metrics():
    txs = Transaction.query.filter_by(user_id=g.current_user.id, type="income").all()
    if not txs:
        return jsonify({
            "source_count": 0,
            "total_income": 0.0,
            "top_source_share_pct": 0.0,
            "hhi": 0.0,
            "diversification_score": 0.0,
            "label": "No Data",
        }), 200

    by_cat = defaultdict(float)
    total = 0.0
    for tx in txs:
        amt = float(tx.amount)
        by_cat[tx.category] += amt
        total += amt

    shares = [v / total for v in by_cat.values()]
    hhi = sum(s * s for s in shares)  # 1.0 = single source, lower = more diversified
    div_score = round((1.0 - hhi) * 100, 1)
    top_share = round(max(shares) * 100, 1)
    if len(by_cat) == 1:
        label = "Concentrated"
    elif div_score >= 50:
        label = "Diversified"
    else:
        label = "Moderate"

    return jsonify({
        "source_count": len(by_cat),
        "total_income": round(total, 2),
        "top_source_share_pct": top_share,
        "hhi": round(hhi, 4),
        "diversification_score": div_score,
        "label": label,
    }), 200
