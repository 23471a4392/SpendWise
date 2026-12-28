from datetime import date
from flask import Blueprint, g, jsonify, request
from sqlalchemy import func
from extensions import db
from models.finance import Loan, SavingsGoal, Transaction
from models.investment import InvestmentHolding
from models.networth import NetWorthSnapshot
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date

networth_bp = Blueprint("networth", __name__, url_prefix="/api/net-worth")


def _compute_live_net_worth(user_id: int) -> dict:
    total_income = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == user_id, Transaction.type == "income")
        .scalar()
    )
    total_expense = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0.0))
        .filter(Transaction.user_id == user_id, Transaction.type == "expense")
        .scalar()
    )
    cash_balance = round(total_income - total_expense, 2)
    savings_total = round(
        sum(float(s.current_amount) for s in SavingsGoal.query.filter_by(user_id=user_id).all()), 2
    )
    investments_total = round(
        sum(float(h.quantity) * float(h.current_price) for h in InvestmentHolding.query.filter_by(user_id=user_id).all()),
        2,
    )
    liabilities_total = round(
        sum(float(l.remaining_balance) for l in Loan.query.filter_by(user_id=user_id, status="active").all()), 2
    )
    total_assets = round(max(0.0, cash_balance) + savings_total + investments_total, 2)
    net_worth = round(cash_balance + savings_total + investments_total - liabilities_total, 2)
    return {
        "cash_balance": cash_balance,
        "savings_total": savings_total,
        "investments_total": investments_total,
        "total_assets": total_assets,
        "liabilities_total": liabilities_total,
        "net_worth": net_worth,
    }


@networth_bp.get("/history")
@login_required
def get_net_worth_history():
    user_id = g.current_user.id
    live = _compute_live_net_worth(user_id)
    snapshots = (
        NetWorthSnapshot.query.filter_by(user_id=user_id)
        .order_by(NetWorthSnapshot.snapshot_date.asc(), NetWorthSnapshot.id.asc())
        .all()
    )
    items = [s.to_dict() for s in snapshots]

    delta = 0.0
    delta_pct = 0.0
    if items:
        first_nw = items[0]["net_worth"]
        delta = round(live["net_worth"] - first_nw, 2)
        if abs(first_nw) > 0:
            delta_pct = round((delta / abs(first_nw)) * 100, 1)

    return jsonify({
        "current": live,
        "snapshots": items,
        "delta_since_first": delta,
        "delta_pct": delta_pct,
    }), 200


@networth_bp.post("/snapshots")
@login_required
def capture_snapshot():
    data = request.get_json(silent=True) or {}
    snap_date = date.today()
    if data.get("snapshot_date"):
        ok_d, d_err = parse_iso_date(data.get("snapshot_date"), "Snapshot date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        snap_date = d_err

    live = _compute_live_net_worth(g.current_user.id)
    snap = NetWorthSnapshot(
        user_id=g.current_user.id,
        snapshot_date=snap_date,
        cash_balance=live["cash_balance"],
        savings_total=live["savings_total"],
        investments_total=live["investments_total"],
        liabilities_total=live["liabilities_total"],
        net_worth=live["net_worth"],
        note=str(data.get("note", "")).strip()[:255],
    )
    db.session.add(snap)
    db.session.commit()
    return jsonify({"snapshot": snap.to_dict()}), 201


@networth_bp.delete("/snapshots/<int:snap_id>")
@login_required
def delete_snapshot(snap_id: int):
    snap = NetWorthSnapshot.query.filter_by(id=snap_id, user_id=g.current_user.id).first()
    if not snap:
        return jsonify({"error": "Snapshot not found."}), 404
    db.session.delete(snap)
    db.session.commit()
    return jsonify({"message": "Snapshot deleted."}), 200
