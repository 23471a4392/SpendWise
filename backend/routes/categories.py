from flask import Blueprint, g, jsonify, request
from sqlalchemy import func, or_
from extensions import db
from models.finance import Budget, Category, Transaction
from utils.auth_decorators import login_required

categories_bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@categories_bp.get("")
@login_required
def list_categories():
    cat_type = request.args.get("type", "").strip().lower()
    query = Category.query.filter(
        or_(Category.user_id.is_(None), Category.user_id == g.current_user.id)
    )
    if cat_type in ("income", "expense"):
        query = query.filter(Category.type == cat_type)

    cats = query.order_by(Category.is_system.desc(), Category.name.asc()).all()
    return jsonify({"categories": [c.to_dict() for c in cats]}), 200


@categories_bp.get("/usage")
@login_required
def category_usage_stats():
    user_id = g.current_user.id
    tx_rows = (
        db.session.query(
            Transaction.type,
            Transaction.category,
            func.count(Transaction.id),
            func.coalesce(func.sum(Transaction.amount), 0.0),
        )
        .filter(Transaction.user_id == user_id)
        .group_by(Transaction.type, Transaction.category)
        .all()
    )
    budget_rows = (
        db.session.query(Budget.category, func.count(Budget.id))
        .filter(Budget.user_id == user_id)
        .group_by(Budget.category)
        .all()
    )
    budget_counts = {cat: int(cnt) for cat, cnt in budget_rows}

    usage = []
    for tx_type, cat, cnt, total in tx_rows:
        usage.append({
            "type": tx_type,
            "category": cat,
            "transaction_count": int(cnt),
            "total_amount": round(float(total), 2),
            "budget_count": budget_counts.get(cat, 0),
        })
    usage.sort(key=lambda r: r["total_amount"], reverse=True)
    return jsonify({"usage": usage, "category_count": len(usage)}), 200


@categories_bp.post("")
@login_required
def create_category():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    cat_type = str(data.get("type", "expense")).strip().lower()
    if not name or len(name) > 80:
        return jsonify({"error": "Category name is required (max 80 characters)."}), 400
    if cat_type not in ("income", "expense"):
        return jsonify({"error": "Type must be 'income' or 'expense'."}), 400

    existing = Category.query.filter(
        or_(Category.user_id.is_(None), Category.user_id == g.current_user.id),
        Category.name.ilike(name),
        Category.type == cat_type,
    ).first()
    if existing:
        return jsonify({"error": "A category with this name and type already exists."}), 409

    subcategories = data.get("subcategories", [])
    if isinstance(subcategories, str):
        subcategories = [s.strip() for s in subcategories.split(",") if s.strip()]

    color = str(data.get("color", "#10B981")).strip() or "#10B981"
    cat = Category(
        user_id=g.current_user.id,
        name=name,
        type=cat_type,
        icon=str(data.get("icon", "tag")).strip()[:40] or "tag",
        color=color[:20],
        is_system=False,
    )
    cat.set_subcategories(subcategories)
    db.session.add(cat)
    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 201


@categories_bp.put("/<int:cat_id>")
@login_required
def update_category(cat_id: int):
    cat = Category.query.filter_by(id=cat_id, user_id=g.current_user.id).first()
    if not cat:
        return jsonify({"error": "Custom category not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data.get("name", "")).strip()
        if not name or len(name) > 80:
            return jsonify({"error": "Category name is required (max 80 characters)."}), 400
        cat.name = name

    if "subcategories" in data:
        subs = data.get("subcategories", [])
        if isinstance(subs, str):
            subs = [s.strip() for s in subs.split(",") if s.strip()]
        cat.set_subcategories(subs)

    if "color" in data and str(data["color"]).strip():
        cat.color = str(data["color"]).strip()[:20]

    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 200


@categories_bp.delete("/<int:cat_id>")
@login_required
def delete_category(cat_id: int):
    cat = Category.query.filter_by(id=cat_id, user_id=g.current_user.id).first()
    if not cat:
        return jsonify({"error": "Custom category not found."}), 404

    db.session.delete(cat)
    db.session.commit()
    return jsonify({"message": "Category deleted."}), 200
