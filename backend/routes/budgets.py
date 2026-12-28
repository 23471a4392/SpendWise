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


@budgets_bp.post("/copy-month")
@login_required
def copy_month_budgets():
    data = request.get_json(silent=True) or {}
    today = date.today()
    try:
        target_month = int(data.get("target_month", today.month))
        target_year = int(data.get("target_year", today.year))
        default_src_month = 12 if target_month == 1 else target_month - 1
        default_src_year = target_year - 1 if target_month == 1 else target_year
        source_month = int(data.get("source_month", default_src_month))
        source_year = int(data.get("source_year", default_src_year))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid source and target month/year are required."}), 400

    rollover = bool(data.get("rollover_unused", False))
    src_budgets = Budget.query.filter_by(user_id=g.current_user.id, month=source_month, year=source_year).all()
    if not src_budgets:
        return jsonify({"created_count": 0, "message": "No source budgets found to copy."}), 200

    existing_cats = {
        b.category
        for b in Budget.query.filter_by(user_id=g.current_user.id, month=target_month, year=target_year).all()
    }
    src_spending = get_month_category_spending(g.current_user.id, source_month, source_year) if rollover else {}

    created_count = 0
    for sb in src_budgets:
        if sb.category in existing_cats:
            continue
        new_limit = float(sb.limit_amount)
        if rollover:
            unused = max(0.0, new_limit - float(src_spending.get(sb.category, 0.0)))
            new_limit = round(new_limit + unused, 2)
        db.session.add(
            Budget(
                user_id=g.current_user.id,
                category=sb.category,
                month=target_month,
                year=target_year,
                limit_amount=new_limit,
                notes=sb.notes,
            )
        )
        created_count += 1

    if created_count:
        db.session.commit()
        sync_user_notifications(g.current_user.id)

    return jsonify({
        "created_count": created_count,
        "source": f"{source_year}-{source_month:02d}",
        "target": f"{target_year}-{target_month:02d}",
    }), 201


@budgets_bp.get("/pace")
@login_required
def get_budget_pace():
    import calendar

    today = date.today()
    try:
        month = int(request.args.get("month", today.month))
        year = int(request.args.get("year", today.year))
    except ValueError:
        return jsonify({"error": "Invalid month or year."}), 400

    days_in_month = calendar.monthrange(year, month)[1]
    if year == today.year and month == today.month:
        days_remaining = max(1, days_in_month - today.day + 1)
    elif date(year, month, 1) > today:
        days_remaining = days_in_month
    else:
        days_remaining = 1

    budgets = Budget.query.filter_by(user_id=g.current_user.id, month=month, year=year).all()
    spending = get_month_category_spending(g.current_user.id, month, year)
    total_limit = sum(float(b.limit_amount) for b in budgets)
    total_spent = sum(float(spending.get(b.category, 0.0)) for b in budgets)
    remaining = max(0.0, total_limit - total_spent)

    return jsonify({
        "month": month,
        "year": year,
        "days_remaining": days_remaining,
        "total_remaining": round(remaining, 2),
        "daily_safe_allowance": round(remaining / days_remaining, 2) if total_limit > 0 else 0.0,
    }), 200
