from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import Budget
from services.finance_calc import get_month_category_spending
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required
from utils.validators import parse_positive_amount

budgets_bp = Blueprint("budgets", __name__, url_prefix="/api/budgets")


@budgets_bp.get("")
@login_required
def list_budgets():
    today = date.today()
    try:
        month = int(request.args.get("month", today.month))
        year = int(request.args.get("year", today.year))
    except ValueError:
        return jsonify({"error": "Invalid month or year parameter."}), 400

    budgets = (
        Budget.query.filter_by(user_id=g.current_user.id, month=month, year=year)
        .order_by(Budget.category.asc())
        .all()
    )
    spending = get_month_category_spending(g.current_user.id, month, year)
    items = [b.to_dict(spent_amount=spending.get(b.category, 0.0)) for b in budgets]

    total_limit = round(sum(i["limit_amount"] for i in items), 2)
    total_spent = round(sum(i["spent_amount"] for i in items), 2)
    total_remaining = round(total_limit - total_spent, 2)
    overall_pct = round((total_spent / total_limit) * 100, 1) if total_limit > 0 else 0.0
    alerts = [i for i in items if i["utilization_pct"] >= 75.0]

    return jsonify({
        "month": month,
        "year": year,
        "budgets": items,
        "summary": {
            "total_limit": total_limit,
            "total_spent": total_spent,
            "total_remaining": total_remaining,
            "overall_utilization_pct": overall_pct,
            "alert_count": len(alerts),
        },
        "alerts": alerts,
    }), 200


@budgets_bp.post("")
@login_required
def create_budget():
    data = request.get_json(silent=True) or {}
    category = str(data.get("category", "")).strip()
    if not category or len(category) > 80:
        return jsonify({"error": "Category is required (max 80 characters)."}), 400

    today = date.today()
    try:
        month = int(data.get("month", today.month))
        year = int(data.get("year", today.year))
        if not (1 <= month <= 12) or not (2000 <= year <= 2100):
            return jsonify({"error": "Month must be 1-12 and year between 2000 and 2100."}), 400
    except (TypeError, ValueError):
        return jsonify({"error": "Valid month and year are required."}), 400

    ok_amt, limit_or_err = parse_positive_amount(data.get("limit_amount"), "Budget limit")
    if not ok_amt:
        return jsonify({"error": limit_or_err}), 400

    existing = Budget.query.filter_by(
        user_id=g.current_user.id,
        category=category,
        month=month,
        year=year,
    ).first()
    if existing:
        return jsonify({"error": f"A budget for {category} in {year}-{month:02d} already exists."}), 409

    budget = Budget(
        user_id=g.current_user.id,
        category=category,
        month=month,
        year=year,
        limit_amount=limit_or_err,
        notes=str(data.get("notes", "")).strip()[:255],
    )
    db.session.add(budget)
    db.session.commit()
    sync_user_notifications(g.current_user.id)

    spending = get_month_category_spending(g.current_user.id, month, year)
    return jsonify({"budget": budget.to_dict(spent_amount=spending.get(category, 0.0))}), 201


@budgets_bp.put("/<int:budget_id>")
@login_required
def update_budget(budget_id: int):
    budget = Budget.query.filter_by(id=budget_id, user_id=g.current_user.id).first()
    if not budget:
        return jsonify({"error": "Budget not found."}), 404

    data = request.get_json(silent=True) or {}
    if "limit_amount" in data:
        ok_amt, limit_or_err = parse_positive_amount(data.get("limit_amount"), "Budget limit")
        if not ok_amt:
            return jsonify({"error": limit_or_err}), 400
        budget.limit_amount = limit_or_err
        budget.alert_75_sent = False
        budget.alert_90_sent = False
        budget.alert_100_sent = False

    if "notes" in data:
        budget.notes = str(data.get("notes", "")).strip()[:255]

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    spending = get_month_category_spending(g.current_user.id, budget.month, budget.year)
    return jsonify({"budget": budget.to_dict(spent_amount=spending.get(budget.category, 0.0))}), 200


@budgets_bp.delete("/<int:budget_id>")
@login_required
def delete_budget(budget_id: int):
    budget = Budget.query.filter_by(id=budget_id, user_id=g.current_user.id).first()
    if not budget:
        return jsonify({"error": "Budget not found."}), 404
    db.session.delete(budget)
    db.session.commit()
    return jsonify({"message": "Budget deleted."}), 200


@budgets_bp.get("/annual")
@login_required
def annual_budget_overview():
    try:
        year = int(request.args.get("year", date.today().year))
    except ValueError:
        return jsonify({"error": "Invalid year parameter."}), 400
    if not (2000 <= year <= 2100):
        return jsonify({"error": "Year must be between 2000 and 2100."}), 400

    budgets = Budget.query.filter_by(user_id=g.current_user.id, year=year).all()
    by_month = {m: [] for m in range(1, 13)}
    for b in budgets:
        by_month[b.month].append(b)

    months = []
    annual_limit = 0.0
    annual_spent = 0.0
    for m in range(1, 13):
        mb = by_month[m]
        if not mb:
            months.append({"month": m, "limit_amount": 0.0, "spent_amount": 0.0, "utilization_pct": 0.0, "budget_count": 0})
            continue
        spending = get_month_category_spending(g.current_user.id, m, year)
        m_limit = round(sum(float(b.limit_amount) for b in mb), 2)
        m_spent = round(sum(float(spending.get(b.category, 0.0)) for b in mb), 2)
        annual_limit += m_limit
        annual_spent += m_spent
        months.append({
            "month": m,
            "limit_amount": m_limit,
            "spent_amount": m_spent,
            "utilization_pct": round((m_spent / m_limit) * 100, 1) if m_limit > 0 else 0.0,
            "budget_count": len(mb),
        })

    return jsonify({
        "year": year,
        "annual_limit": round(annual_limit, 2),
        "annual_spent": round(annual_spent, 2),
        "overall_utilization_pct": round((annual_spent / annual_limit) * 100, 1) if annual_limit > 0 else 0.0,
        "months": months,
    }), 200
