from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.finance import GoalContribution, SavingsGoal
from services.finance_calc import estimate_goal_completion
from services.notification_service import sync_user_notifications
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date, parse_non_negative_amount, parse_positive_amount

goals_bp = Blueprint("goals", __name__, url_prefix="/api/goals")


def _serialize_goal(goal: SavingsGoal) -> dict:
    data = goal.to_dict(include_contributions=True)
    data["projection"] = estimate_goal_completion(goal)
    return data


@goals_bp.get("")
@login_required
def list_goals():
    goals = (
        SavingsGoal.query.filter_by(user_id=g.current_user.id)
        .order_by(SavingsGoal.created_at.desc())
        .all()
    )
    items = [_serialize_goal(goal) for goal in goals]
    total_target = round(sum(i["target_amount"] for i in items), 2)
    total_saved = round(sum(i["current_amount"] for i in items), 2)
    overall_pct = round(min(100.0, (total_saved / total_target) * 100), 1) if total_target > 0 else 0.0
    return jsonify({
        "goals": items,
        "summary": {
            "total_target": total_target,
            "total_saved": total_saved,
            "overall_progress_pct": overall_pct,
            "active_count": sum(1 for i in items if i["status"] == "active"),
            "completed_count": sum(1 for i in items if i["status"] == "completed"),
        },
    }), 200


@goals_bp.post("")
@login_required
def create_goal():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 120:
        return jsonify({"error": "Goal title is required (max 120 characters)."}), 400

    ok_target, target_or_err = parse_positive_amount(data.get("target_amount"), "Target amount")
    if not ok_target:
        return jsonify({"error": target_or_err}), 400

    ok_curr, curr_or_err = parse_non_negative_amount(data.get("current_amount", 0), "Initial saved amount")
    if not ok_curr:
        return jsonify({"error": curr_or_err}), 400

    deadline = None
    if data.get("deadline"):
        ok_dl, dl_or_err = parse_iso_date(data.get("deadline"), "Deadline")
        if not ok_dl:
            return jsonify({"error": dl_or_err}), 400
        deadline = dl_or_err

    status = "completed" if curr_or_err >= target_or_err else "active"
    goal = SavingsGoal(
        user_id=g.current_user.id,
        title=title,
        category=str(data.get("category", "General")).strip()[:60] or "General",
        target_amount=target_or_err,
        current_amount=curr_or_err,
        deadline=deadline,
        status=status,
        notes=str(data.get("notes", "")).strip(),
    )
    db.session.add(goal)
    db.session.flush()

    if curr_or_err > 0:
        db.session.add(
            GoalContribution(
                goal_id=goal.id,
                user_id=g.current_user.id,
                amount=curr_or_err,
                contribution_date=date.today(),
                note="Initial goal deposit",
            )
        )

    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"goal": _serialize_goal(goal)}), 201


@goals_bp.put("/<int:goal_id>")
@login_required
def update_goal(goal_id: int):
    goal = SavingsGoal.query.filter_by(id=goal_id, user_id=g.current_user.id).first()
    if not goal:
        return jsonify({"error": "Savings goal not found."}), 404

    data = request.get_json(silent=True) or {}
    if "title" in data:
        title = str(data.get("title", "")).strip()
        if not title or len(title) > 120:
            return jsonify({"error": "Goal title is required (max 120 characters)."}), 400
        goal.title = title

    if "category" in data:
        goal.category = str(data.get("category", "General")).strip()[:60] or "General"

    if "target_amount" in data:
        ok_t, t_err = parse_positive_amount(data.get("target_amount"), "Target amount")
        if not ok_t:
            return jsonify({"error": t_err}), 400
        goal.target_amount = t_err

    if "current_amount" in data:
        ok_c, c_err = parse_non_negative_amount(data.get("current_amount"), "Current amount")
        if not ok_c:
            return jsonify({"error": c_err}), 400
        goal.current_amount = c_err

    if "deadline" in data:
        if data.get("deadline"):
            ok_dl, dl_err = parse_iso_date(data.get("deadline"), "Deadline")
            if not ok_dl:
                return jsonify({"error": dl_err}), 400
            goal.deadline = dl_err
        else:
            goal.deadline = None

    if "notes" in data:
        goal.notes = str(data.get("notes", "")).strip()

    goal.status = "completed" if goal.current_amount >= goal.target_amount else "active"
    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"goal": _serialize_goal(goal)}), 200


@goals_bp.delete("/<int:goal_id>")
@login_required
def delete_goal(goal_id: int):
    goal = SavingsGoal.query.filter_by(id=goal_id, user_id=g.current_user.id).first()
    if not goal:
        return jsonify({"error": "Savings goal not found."}), 404
    db.session.delete(goal)
    db.session.commit()
    return jsonify({"message": "Savings goal deleted."}), 200


@goals_bp.post("/<int:goal_id>/contribute")
@login_required
def contribute_goal(goal_id: int):
    goal = SavingsGoal.query.filter_by(id=goal_id, user_id=g.current_user.id).first()
    if not goal:
        return jsonify({"error": "Savings goal not found."}), 404

    data = request.get_json(silent=True) or {}
    ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Contribution amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    contrib_date = date.today()
    if data.get("contribution_date"):
        ok_d, d_err = parse_iso_date(data.get("contribution_date"), "Contribution date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        contrib_date = d_err

    contribution = GoalContribution(
        goal_id=goal.id,
        user_id=g.current_user.id,
        amount=amt_or_err,
        contribution_date=contrib_date,
        note=str(data.get("note", "")).strip()[:255],
    )
    goal.current_amount = round(float(goal.current_amount) + amt_or_err, 2)
    if goal.current_amount >= goal.target_amount:
        goal.status = "completed"

    db.session.add(contribution)
    db.session.commit()
    sync_user_notifications(g.current_user.id)
    return jsonify({"goal": _serialize_goal(goal)}), 201


@goals_bp.get("/priorities")
@login_required
def get_goal_priorities():
    today = date.today()
    goals = SavingsGoal.query.filter_by(user_id=g.current_user.id, status="active").all()
    ranked = []
    for goal in goals:
        remaining = round(max(0.0, float(goal.target_amount) - float(goal.current_amount)), 2)
        if goal.deadline:
            days_left = (goal.deadline - today).days
            urgency = "urgent" if days_left <= 30 else ("upcoming" if days_left <= 90 else "flexible")
            required_monthly = round(remaining / max(1.0, days_left / 30.4375), 2) if days_left > 0 else remaining
        else:
            days_left = None
            urgency = "flexible"
            required_monthly = None
        ranked.append({
            "id": goal.id,
            "title": goal.title,
            "remaining_amount": remaining,
            "deadline": goal.deadline.isoformat() if goal.deadline else None,
            "days_remaining": days_left,
            "urgency": urgency,
            "required_monthly": required_monthly,
        })

    urgency_rank = {"urgent": 0, "upcoming": 1, "flexible": 2}
    ranked.sort(key=lambda x: (urgency_rank[x["urgency"]], x["days_remaining"] if x["days_remaining"] is not None else 99999, -x["remaining_amount"]))
    return jsonify({"goals": ranked, "active_count": len(ranked)}), 200
