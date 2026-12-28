from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_
from models.finance import Budget, IncomeSource, Loan, RecurringPayment, SavingsGoal, Transaction
from utils.auth_decorators import login_required

search_bp = Blueprint("search", __name__, url_prefix="/api/search")


@search_bp.get("")
@login_required
def global_search():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify({
            "query": q,
            "results": [],
            "total": 0,
        }), 200

    user_id = g.current_user.id
    pat = f"%{q}%"
    results = []

    txs = (
        Transaction.query.filter(
            Transaction.user_id == user_id,
            or_(
                Transaction.category.ilike(pat),
                Transaction.subcategory.ilike(pat),
                Transaction.description.ilike(pat),
                Transaction.payment_method.ilike(pat),
            ),
        )
        .order_by(Transaction.transaction_date.desc())
        .limit(8)
        .all()
    )
    for tx in txs:
        results.append({
            "kind": "transaction",
            "id": tx.id,
            "title": tx.description or tx.category,
            "subtitle": f"{tx.type.capitalize()} · {tx.category} · {tx.transaction_date.isoformat()}",
            "amount": round(float(tx.amount), 2),
            "route": "/transactions",
        })

    goals = SavingsGoal.query.filter(
        SavingsGoal.user_id == user_id,
        or_(SavingsGoal.title.ilike(pat), SavingsGoal.category.ilike(pat)),
    ).limit(5).all()
    for goal in goals:
        results.append({
            "kind": "goal",
            "id": goal.id,
            "title": goal.title,
            "subtitle": f"Savings Goal · {goal.category}",
            "amount": round(float(goal.current_amount), 2),
            "route": "/goals",
        })

    recurring = RecurringPayment.query.filter(
        RecurringPayment.user_id == user_id,
        or_(RecurringPayment.title.ilike(pat), RecurringPayment.category.ilike(pat)),
    ).limit(5).all()
    for rp in recurring:
        results.append({
            "kind": "recurring",
            "id": rp.id,
            "title": rp.title,
            "subtitle": f"Recurring ({rp.frequency}) · Due {rp.next_due_date.isoformat()}",
            "amount": round(float(rp.amount), 2),
            "route": "/recurring",
        })

    loans = Loan.query.filter(
        Loan.user_id == user_id,
        or_(Loan.name.ilike(pat), Loan.lender.ilike(pat)),
    ).limit(5).all()
    for loan in loans:
        results.append({
            "kind": "loan",
            "id": loan.id,
            "title": loan.name,
            "subtitle": f"Loan · {loan.lender or 'Lender'} · {loan.status}",
            "amount": round(float(loan.remaining_balance), 2),
            "route": "/debts",
        })

    budgets = Budget.query.filter(
        Budget.user_id == user_id,
        Budget.category.ilike(pat),
    ).limit(5).all()
    for b in budgets:
        results.append({
            "kind": "budget",
            "id": b.id,
            "title": f"{b.category} Budget",
            "subtitle": f"Monthly Budget · {b.year}-{b.month:02d}",
            "amount": round(float(b.limit_amount), 2),
            "route": "/budgets",
        })

    sources = IncomeSource.query.filter(
        IncomeSource.user_id == user_id,
        or_(IncomeSource.name.ilike(pat), IncomeSource.category.ilike(pat)),
    ).limit(5).all()
    for src in sources:
        results.append({
            "kind": "income_source",
            "id": src.id,
            "title": src.name,
            "subtitle": f"Income Source · {src.category}",
            "amount": round(float(src.expected_monthly_amount), 2),
            "route": "/income",
        })

    return jsonify({
        "query": q,
        "results": results,
        "total": len(results),
    }), 200
