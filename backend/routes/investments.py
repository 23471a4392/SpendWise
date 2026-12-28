from collections import defaultdict
from datetime import date
from flask import Blueprint, g, jsonify, request
from sqlalchemy import func
from extensions import db
from models.finance import Loan, SavingsGoal, Transaction
from models.investment import InvestmentHolding, InvestmentTransaction
from utils.auth_decorators import login_required
from utils.validators import parse_iso_date, parse_non_negative_amount, parse_positive_amount

investments_bp = Blueprint("investments", __name__, url_prefix="/api/investments")

ASSET_TYPES = {"Equity", "ETF", "Bond", "Mutual Fund", "Crypto", "Real Estate", "Commodity", "Cash Equivalent"}


@investments_bp.get("")
@login_required
def get_portfolio_and_net_worth():
    user_id = g.current_user.id
    holdings = (
        InvestmentHolding.query.filter_by(user_id=user_id)
        .order_by(InvestmentHolding.updated_at.desc())
        .all()
    )
    items = [h.to_dict(include_trades=True) for h in holdings]

    total_cost_basis = round(sum(i["cost_basis"] for i in items), 2)
    total_market_value = round(sum(i["market_value"] for i in items), 2)
    unrealized_gain = round(total_market_value - total_cost_basis, 2)
    unrealized_pct = round((unrealized_gain / total_cost_basis) * 100, 2) if total_cost_basis > 0 else 0.0

    total_dividends = float(
        db.session.query(func.coalesce(func.sum(InvestmentTransaction.total_amount), 0.0))
        .filter(InvestmentTransaction.user_id == user_id, InvestmentTransaction.action == "dividend")
        .scalar()
    )

    allocation_map = defaultdict(float)
    for item in items:
        allocation_map[item["asset_type"]] += item["market_value"]
    allocation = [
        {
            "asset_type": k,
            "value": round(v, 2),
            "share_pct": round((v / total_market_value) * 100, 1) if total_market_value > 0 else 0.0,
        }
        for k, v in sorted(allocation_map.items(), key=lambda x: x[1], reverse=True)
    ]

    # Net worth calculation from real DB ledgers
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
    debt_total = round(
        sum(float(l.remaining_balance) for l in Loan.query.filter_by(user_id=user_id, status="active").all()), 2
    )
    total_assets = round(max(0.0, cash_balance) + savings_total + total_market_value, 2)
    net_worth = round(cash_balance + savings_total + total_market_value - debt_total, 2)

    return jsonify({
        "holdings": items,
        "summary": {
            "total_cost_basis": total_cost_basis,
            "total_market_value": total_market_value,
            "unrealized_gain_loss": unrealized_gain,
            "unrealized_gain_loss_pct": unrealized_pct,
            "total_dividends": round(total_dividends, 2),
            "holdings_count": len(items),
        },
        "allocation": allocation,
        "net_worth": {
            "cash_balance": cash_balance,
            "savings_goals": savings_total,
            "investments": total_market_value,
            "total_assets": total_assets,
            "total_liabilities": debt_total,
            "net_worth": net_worth,
        },
    }), 200


@investments_bp.post("")
@login_required
def create_holding():
    data = request.get_json(silent=True) or {}
    symbol = str(data.get("symbol", "")).strip().upper()[:20]
    name = str(data.get("name", "")).strip()[:120]
    if not symbol or not name:
        return jsonify({"error": "Symbol and asset name are required."}), 400

    asset_type = str(data.get("asset_type", "Equity")).strip()
    if asset_type not in ASSET_TYPES:
        asset_type = "Equity"

    ok_qty, qty_or_err = parse_non_negative_amount(data.get("quantity", 0), "Quantity")
    if not ok_qty:
        return jsonify({"error": qty_or_err}), 400

    ok_cost, cost_or_err = parse_non_negative_amount(data.get("avg_cost_price", 0), "Average cost price")
    if not ok_cost:
        return jsonify({"error": cost_or_err}), 400

    ok_curr, curr_or_err = parse_non_negative_amount(
        data.get("current_price", cost_or_err), "Current market price"
    )
    if not ok_curr:
        return jsonify({"error": curr_or_err}), 400

    holding = InvestmentHolding(
        user_id=g.current_user.id,
        symbol=symbol,
        name=name,
        asset_type=asset_type,
        quantity=qty_or_err,
        avg_cost_price=cost_or_err,
        current_price=curr_or_err,
        notes=str(data.get("notes", "")).strip()[:255],
    )
    db.session.add(holding)
    db.session.flush()

    if qty_or_err > 0 and cost_or_err > 0:
        db.session.add(
            InvestmentTransaction(
                holding_id=holding.id,
                user_id=g.current_user.id,
                action="buy",
                quantity=qty_or_err,
                unit_price=cost_or_err,
                total_amount=round(qty_or_err * cost_or_err, 2),
                trade_date=date.today(),
                note="Initial holding position",
            )
        )

    db.session.commit()
    return jsonify({"holding": holding.to_dict(include_trades=True)}), 201


@investments_bp.put("/<int:holding_id>")
@login_required
def update_holding(holding_id: int):
    holding = InvestmentHolding.query.filter_by(id=holding_id, user_id=g.current_user.id).first()
    if not holding:
        return jsonify({"error": "Investment holding not found."}), 404

    data = request.get_json(silent=True) or {}
    if "symbol" in data and str(data["symbol"]).strip():
        holding.symbol = str(data["symbol"]).strip().upper()[:20]
    if "name" in data and str(data["name"]).strip():
        holding.name = str(data["name"]).strip()[:120]
    if "asset_type" in data:
        at = str(data["asset_type"]).strip()
        if at in ASSET_TYPES:
            holding.asset_type = at
    if "current_price" in data:
        ok_p, p_err = parse_non_negative_amount(data["current_price"], "Current price")
        if not ok_p:
            return jsonify({"error": p_err}), 400
        holding.current_price = p_err
    if "notes" in data:
        holding.notes = str(data["notes"]).strip()[:255]

    db.session.commit()
    return jsonify({"holding": holding.to_dict(include_trades=True)}), 200


@investments_bp.delete("/<int:holding_id>")
@login_required
def delete_holding(holding_id: int):
    holding = InvestmentHolding.query.filter_by(id=holding_id, user_id=g.current_user.id).first()
    if not holding:
        return jsonify({"error": "Investment holding not found."}), 404
    db.session.delete(holding)
    db.session.commit()
    return jsonify({"message": "Investment holding deleted."}), 200


@investments_bp.post("/<int:holding_id>/trade")
@login_required
def record_trade(holding_id: int):
    holding = InvestmentHolding.query.filter_by(id=holding_id, user_id=g.current_user.id).first()
    if not holding:
        return jsonify({"error": "Investment holding not found."}), 404

    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "buy")).strip().lower()
    if action not in {"buy", "sell", "dividend"}:
        return jsonify({"error": "Action must be buy, sell, or dividend."}), 400

    trade_date = date.today()
    if data.get("trade_date"):
        ok_d, d_err = parse_iso_date(data.get("trade_date"), "Trade date")
        if not ok_d:
            return jsonify({"error": d_err}), 400
        trade_date = d_err

    if action == "dividend":
        ok_amt, amt_or_err = parse_positive_amount(data.get("total_amount"), "Dividend amount")
        if not ok_amt:
            return jsonify({"error": amt_or_err}), 400
        tx = InvestmentTransaction(
            holding_id=holding.id,
            user_id=g.current_user.id,
            action="dividend",
            quantity=0.0,
            unit_price=0.0,
            total_amount=amt_or_err,
            trade_date=trade_date,
            note=str(data.get("note", "Dividend payout")).strip()[:255],
        )
        db.session.add(tx)
        db.session.commit()
        return jsonify({"holding": holding.to_dict(include_trades=True), "trade": tx.to_dict()}), 201

    ok_qty, qty_or_err = parse_positive_amount(data.get("quantity"), "Quantity")
    if not ok_qty:
        return jsonify({"error": qty_or_err}), 400

    ok_price, price_or_err = parse_positive_amount(data.get("unit_price"), "Unit price")
    if not ok_price:
        return jsonify({"error": price_or_err}), 400

    if action == "sell":
        if qty_or_err > float(holding.quantity):
            return jsonify({"error": "Cannot sell more units than currently held."}), 400
        holding.quantity = round(float(holding.quantity) - qty_or_err, 6)
        holding.current_price = price_or_err
    else:
        old_qty = float(holding.quantity)
        old_cost = float(holding.avg_cost_price)
        new_qty = old_qty + qty_or_err
        weighted_cost = ((old_qty * old_cost) + (qty_or_err * price_or_err)) / new_qty
        holding.quantity = round(new_qty, 6)
        holding.avg_cost_price = round(weighted_cost, 4)
        holding.current_price = price_or_err

    tx = InvestmentTransaction(
        holding_id=holding.id,
        user_id=g.current_user.id,
        action=action,
        quantity=qty_or_err,
        unit_price=price_or_err,
        total_amount=round(qty_or_err * price_or_err, 2),
        trade_date=trade_date,
        note=str(data.get("note", "")).strip()[:255],
    )
    db.session.add(tx)
    db.session.commit()
    return jsonify({"holding": holding.to_dict(include_trades=True), "trade": tx.to_dict()}), 201


@investments_bp.post("/rebalance")
@login_required
def calculate_rebalance_plan():
    data = request.get_json(silent=True) or {}
    targets = data.get("targets")
    if not isinstance(targets, dict) or not targets:
        return jsonify({"error": "targets must be a non-empty object mapping asset_type to percentage."}), 400

    try:
        total_pct = round(sum(float(v) for v in targets.values()), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "Target allocation values must be numeric."}), 400

    if abs(total_pct - 100.0) > 0.1:
        return jsonify({"error": f"Target allocations must sum to 100% (got {total_pct}%)."}), 400

    holdings = InvestmentHolding.query.filter_by(user_id=g.current_user.id).all()
    current_by_type = defaultdict(float)
    total_val = 0.0
    for h in holdings:
        mv = float(h.quantity) * float(h.current_price)
        current_by_type[h.asset_type] += mv
        total_val += mv

    extra_cash = float(data.get("additional_cash", 0.0) or 0.0)
    target_total = max(0.0, total_val + extra_cash)

    all_types = sorted(set(current_by_type.keys()) | set(targets.keys()))
    plan = []
    for asset_type in all_types:
        curr_val = round(current_by_type.get(asset_type, 0.0), 2)
        tgt_pct = float(targets.get(asset_type, 0.0))
        tgt_val = round(target_total * (tgt_pct / 100.0), 2)
        diff = round(tgt_val - curr_val, 2)
        action = "buy" if diff > 0.01 else ("sell" if diff < -0.01 else "hold")
        plan.append({
            "asset_type": asset_type,
            "current_value": curr_val,
            "current_pct": round((curr_val / total_val) * 100, 1) if total_val > 0 else 0.0,
            "target_pct": round(tgt_pct, 1),
            "target_value": tgt_val,
            "delta_amount": diff,
            "action": action,
        })

    return jsonify({
        "current_portfolio_value": round(total_val, 2),
        "additional_cash": round(extra_cash, 2),
        "projected_portfolio_value": round(target_total, 2),
        "plan": plan,
    }), 200
