from datetime import date
from flask import Blueprint, g, jsonify, request
from extensions import db
from models.splits import SplitExpense, SplitGroup, SplitShare
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date, parse_positive_amount

splits_bp = Blueprint("splits", __name__, url_prefix="/api/splits")


@splits_bp.get("/groups")
@login_required
def list_groups():
    groups = (
        SplitGroup.query.filter_by(user_id=g.current_user.id)
        .order_by(SplitGroup.created_at.desc())
        .all()
    )
    return jsonify({"groups": [grp.to_dict(include_expenses=True) for grp in groups]}), 200


@splits_bp.post("/groups")
@login_required
def create_group():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 120:
        return jsonify({"error": "Group name is required (max 120 characters)."}), 400

    members = data.get("members", [])
    if isinstance(members, str):
        members = [m.strip() for m in members.split(",") if m.strip()]
    if len(members) < 2:
        return jsonify({"error": "At least 2 members are required for a split group."}), 400

    grp = SplitGroup(
        user_id=g.current_user.id,
        name=name,
        notes=str(data.get("notes", "")).strip()[:255],
    )
    grp.set_members(members)
    db.session.add(grp)
    db.session.commit()
    return jsonify({"group": grp.to_dict(include_expenses=True)}), 201


@splits_bp.delete("/groups/<int:group_id>")
@login_required
def delete_group(group_id: int):
    grp = SplitGroup.query.filter_by(id=group_id, user_id=g.current_user.id).first()
    if not grp:
        return jsonify({"error": "Split group not found."}), 404
    db.session.delete(grp)
    db.session.commit()
    return jsonify({"message": "Split group deleted."}), 200


@splits_bp.post("/groups/<int:group_id>/expenses")
@login_required
def add_split_expense(group_id: int):
    grp = SplitGroup.query.filter_by(id=group_id, user_id=g.current_user.id).first()
    if not grp:
        return jsonify({"error": "Split group not found."}), 404

    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 140:
        return jsonify({"error": "Expense title is required."}), 400

    ok_amt, amt_or_err = parse_positive_amount(data.get("amount"), "Expense amount")
    if not ok_amt:
        return jsonify({"error": amt_or_err}), 400

    members = grp.get_members()
    paid_by = str(data.get("paid_by", "")).strip()
    if paid_by not in members:
        return jsonify({"error": "Payer must be a member of this group."}), 400

    exp_date = date.today()
    if data.get("expense_date"):
        ok_d, d_err = parse_iso_date(data.get("expense_date"), "Expense date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        exp_date = d_err

    custom_shares = data.get("custom_shares")
    share_rows: list[tuple[str, float]] = []

    if isinstance(custom_shares, dict) and custom_shares:
        total_custom = round(sum(float(v) for v in custom_shares.values()), 2)
        if abs(total_custom - amt_or_err) > 0.05:
            return jsonify({"error": f"Custom shares ({total_custom:.2f}) must sum to expense amount ({amt_or_err:.2f})."}), 400
        for member_name, share_val in custom_shares.items():
            if member_name in members and float(share_val) > 0:
                share_rows.append((member_name, round(float(share_val), 2)))
    else:
        split_among = data.get("split_among") or members
        valid_members = [m for m in split_among if m in members]
        if not valid_members:
            valid_members = members
        per_person = round(amt_or_err / len(valid_members), 2)
        remainder = round(amt_or_err - per_person * len(valid_members), 2)
        for idx, member_name in enumerate(valid_members):
            owed = round(per_person + (remainder if idx == 0 else 0.0), 2)
            share_rows.append((member_name, owed))

    expense = SplitExpense(
        group_id=grp.id,
        user_id=g.current_user.id,
        title=title,
        amount=amt_or_err,
        paid_by=paid_by,
        expense_date=exp_date,
    )
    db.session.add(expense)
    db.session.flush()

    for member_name, owed in share_rows:
        db.session.add(
            SplitShare(
                expense_id=expense.id,
                member_name=member_name,
                owed_amount=owed,
                is_settled=(member_name == paid_by),
            )
        )

    db.session.commit()
    return jsonify({"group": grp.to_dict(include_expenses=True)}), 201


@splits_bp.post("/shares/<int:share_id>/settle")
@login_required
def settle_share(share_id: int):
    share = db.session.get(SplitShare, share_id)
    if not share or share.expense.user_id != g.current_user.id:
        return jsonify({"error": "Split share not found."}), 404
    share.is_settled = True
    db.session.commit()
    return jsonify({"group": share.expense.group.to_dict(include_expenses=True)}), 200
