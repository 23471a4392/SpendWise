from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import CategorizationRule, Transaction
from services.auth_service import log_audit
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required

rules_bp = Blueprint("rules", __name__, url_prefix="/api/rules")


@rules_bp.get("")
@login_required
def list_rules():
    rules = (
        CategorizationRule.query.filter_by(user_id=g.current_user.id)
        .order_by(CategorizationRule.priority.desc(), CategorizationRule.id.desc())
        .all()
    )
    return jsonify({"rules": [r.to_dict() for r in rules]}), 200


@rules_bp.post("")
@login_required
def create_rule():
    data = request.get_json(silent=True) or {}
    keyword = str(data.get("keyword", "")).strip()
    target_category = str(data.get("target_category", "")).strip()
    target_subcategory = str(data.get("target_subcategory", "")).strip()
    match_field = str(data.get("match_field", "description")).strip().lower()
    tx_type = str(data.get("tx_type", "expense")).strip().lower()

    if not keyword:
        return jsonify({"error": "Keyword is required."}), 400
    if not target_category:
        return jsonify({"error": "Target category is required."}), 400
    if match_field not in {"description", "payment_method", "any"}:
        return jsonify({"error": "Invalid match_field."}), 400
    if tx_type not in {"expense", "income"}:
        return jsonify({"error": "Invalid tx_type."}), 400

    try:
        priority = int(data.get("priority", 10))
    except (TypeError, ValueError):
        return jsonify({"error": "Priority must be an integer."}), 400

    rule = CategorizationRule(
        user_id=g.current_user.id,
        keyword=keyword[:120],
        match_field=match_field,
        tx_type=tx_type,
        target_category=target_category[:80],
        target_subcategory=target_subcategory[:80],
        priority=priority,
    )
    db.session.add(rule)
    db.session.commit()
    log_audit(g.current_user.id, "create_rule", f"Created rule '{rule.keyword}' -> {rule.target_category}")
    return jsonify({"rule": rule.to_dict()}), 201


@rules_bp.delete("/<int:rule_id>")
@login_required
def delete_rule(rule_id: int):
    rule = CategorizationRule.query.filter_by(id=rule_id, user_id=g.current_user.id).first()
    if not rule:
        return jsonify({"error": "Rule not found."}), 404
    db.session.delete(rule)
    db.session.commit()
    return jsonify({"message": "Rule deleted."}), 200


@rules_bp.post("/apply")
@login_required
def apply_rules():
    data = request.get_json(silent=True) or {}
    only_uncategorized = bool(data.get("only_uncategorized", False))

    rules = (
        CategorizationRule.query.filter_by(user_id=g.current_user.id)
        .order_by(CategorizationRule.priority.desc(), CategorizationRule.id.desc())
        .all()
    )
    if not rules:
        return jsonify({"updated_count": 0, "message": "No categorization rules defined."}), 200

    tx_query = Transaction.query.filter_by(user_id=g.current_user.id)
    if only_uncategorized:
        tx_query = tx_query.filter(Transaction.category.in_(["Other", "Uncategorized", ""]))
    txs = tx_query.all()

    updated_ids = []
    for tx in txs:
        desc_l = (tx.description or "").lower()
        pm_l = (tx.payment_method or "").lower()
        for rule in rules:
            if rule.tx_type != tx.type:
                continue
            kw = rule.keyword.lower()
            matched = (
                (rule.match_field == "description" and kw in desc_l)
                or (rule.match_field == "payment_method" and kw in pm_l)
                or (rule.match_field == "any" and (kw in desc_l or kw in pm_l))
            )
            if matched:
                if tx.category != rule.target_category or (rule.target_subcategory and tx.subcategory != rule.target_subcategory):
                    tx.category = rule.target_category
                    if rule.target_subcategory:
                        tx.subcategory = rule.target_subcategory
                    updated_ids.append(tx.id)
                break

    if updated_ids:
        db.session.commit()
        sync_user_notifications(g.current_user.id)
        log_audit(g.current_user.id, "apply_rules", f"Auto-categorized {len(updated_ids)} transactions")

    return jsonify({"updated_count": len(updated_ids), "updated_ids": updated_ids[:25]}), 200
