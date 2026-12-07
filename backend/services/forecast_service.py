import math
from collections import defaultdict
from datetime import date
from models.finance import Transaction, Budget, RecurringPayment
from services.finance_calc import add_months


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _std(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    avg = _mean(values)
    variance = sum((v - avg) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(variance)


def _linear_slope(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    x_mean = (n - 1) / 2.0
    y_mean = _mean(values)
    num = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(values))
    den = sum((i - x_mean) ** 2 for i in range(n))
    return (num / den) if den > 0 else 0.0


def _weighted_moving_average(values: list[float]) -> float:
    if not values:
        return 0.0
    # More recent months receive linearly higher weights (1, 2, ..., n)
    weights = list(range(1, len(values) + 1))
    return sum(v * w for v, w in zip(values, weights)) / sum(weights)


def detect_unusual_expenses(expenses: list[Transaction]) -> list[dict]:
    """Detect statistically unusual expense transactions using leave-one-out baseline."""
    if len(expenses) < 3:
        return []

    by_cat = defaultdict(list)
    for tx in expenses:
        by_cat[tx.category].append(tx)

    unusual = []
    seen_ids = set()

    for category, items in by_cat.items():
        if len(items) >= 3:
            amounts = [float(t.amount) for t in items]
            for idx, t in enumerate(items):
                amt = float(t.amount)
                others = [a for j, a in enumerate(amounts) if j != idx]
                base_avg = _mean(others)
                base_sd = _std(others)
                threshold = max(base_avg + 2.0 * base_sd, base_avg * 1.6) if base_sd > 0 else base_avg * 1.6
                if base_avg > 0 and amt > threshold:
                    seen_ids.add(t.id)
                    ratio = round(amt / base_avg, 2)
                    unusual.append({
                        "transaction_id": t.id,
                        "date": t.transaction_date.isoformat(),
                        "category": t.category,
                        "subcategory": t.subcategory,
                        "description": t.description or t.category,
                        "amount": round(amt, 2),
                        "category_average": round(base_avg, 2),
                        "multiplier": ratio,
                        "reason": f"{ratio}x above your {category} baseline ({base_avg:.2f})",
                    })

    # Global leave-one-out fallback check
    all_amounts = [float(t.amount) for t in expenses]
    for idx, t in enumerate(expenses):
        if t.id in seen_ids:
            continue
        amt = float(t.amount)
        others = [a for j, a in enumerate(all_amounts) if j != idx]
        g_avg = _mean(others)
        g_sd = _std(others)
        g_threshold = max(g_avg + 2.2 * g_sd, g_avg * 2.2) if g_sd > 0 else g_avg * 2.2
        if g_avg > 0 and amt > g_threshold:
            ratio = round(amt / g_avg, 2)
            unusual.append({
                "transaction_id": t.id,
                "date": t.transaction_date.isoformat(),
                "category": t.category,
                "subcategory": t.subcategory,
                "description": t.description or t.category,
                "amount": round(amt, 2),
                "category_average": round(g_avg, 2),
                "multiplier": ratio,
                "reason": f"Global outlier: {ratio}x above overall baseline ({g_avg:.2f})",
            })

    unusual.sort(key=lambda item: item["amount"], reverse=True)
    return unusual[:10]


def generate_expense_forecast(user_id: int) -> dict:
    """Transparent statistical forecasting model grounded in real database transactions."""
    today = date.today()
    next_month_date = add_months(today.replace(day=1), 1)
    target_month_label = next_month_date.strftime("%Y-%m")

    expenses = (
        Transaction.query.filter_by(user_id=user_id, type="expense")
        .order_by(Transaction.transaction_date.asc())
        .all()
    )
    incomes = (
        Transaction.query.filter_by(user_id=user_id, type="income")
        .order_by(Transaction.transaction_date.asc())
        .all()
    )

    if not expenses:
        return {
            "target_month": target_month_label,
            "has_sufficient_data": False,
            "data_status": "insufficient",
            "months_of_history": 0,
            "transaction_count": 0,
            "predicted_total_expense": 0.0,
            "predicted_range": {"low": 0.0, "high": 0.0},
            "confidence_score": 0,
            "confidence_label": "Insufficient Data",
            "methodology": "Weighted Moving Average + Linear Trend Regression",
            "explanation": (
                "No historical expense transactions found yet. Add expense records across at least "
                "2-3 distinct months to generate reliable statistical forecasts."
            ),
            "monthly_history": [],
            "category_predictions": [],
            "spending_patterns": [],
            "unusual_expenses": [],
            "savings_recommendations": [],
        }

    # Aggregate monthly totals and category-by-month matrix
    monthly_totals: dict[str, float] = defaultdict(float)
    monthly_income: dict[str, float] = defaultdict(float)
    cat_monthly: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))

    for tx in expenses:
        ym = tx.transaction_date.strftime("%Y-%m")
        amt = float(tx.amount)
        monthly_totals[ym] += amt
        cat_monthly[tx.category][ym] += amt

    for tx in incomes:
        ym = tx.transaction_date.strftime("%Y-%m")
        monthly_income[ym] += float(tx.amount)

    sorted_months = sorted(monthly_totals.keys())
    num_months = len(sorted_months)
    totals_series = [round(monthly_totals[m], 2) for m in sorted_months]

    # Model calculation: blend Weighted Moving Average (70%) + Linear Trend Extrapolation (30%)
    wma = _weighted_moving_average(totals_series)
    slope = _linear_slope(totals_series) if num_months >= 2 else 0.0
    last_val = totals_series[-1]
    trend_proj = max(0.0, last_val + slope * 0.5)

    if num_months == 1:
        predicted_total = round(totals_series[0], 2)
    else:
        predicted_total = round(max(0.0, 0.70 * wma + 0.30 * trend_proj), 2)

    # Active recurring obligations floor check
    active_recurring_monthly = sum(
        float(rp.amount)
        for rp in RecurringPayment.query.filter_by(user_id=user_id, is_active=True, frequency="monthly").all()
    )

    std_dev = _std(totals_series)
    cv = (std_dev / _mean(totals_series)) if _mean(totals_series) > 0 else 1.0

    # Confidence scoring based strictly on data depth and variance stability
    if num_months == 1:
        confidence = 22
        data_status = "limited"
        has_sufficient = False
        explanation = (
            f"Only 1 month ({sorted_months[0]}) of expense history is available ({len(expenses)} transactions). "
            "Prediction currently mirrors that month's spending. Record expenses over 2-3+ months for trend-adjusted accuracy."
        )
    elif num_months == 2:
        confidence = max(35, min(62, int(round(65 - cv * 30))))
        data_status = "moderate"
        has_sufficient = True
        explanation = (
            f"Based on 2 months of history ({sorted_months[0]} to {sorted_months[-1]}), using 70% weighted "
            "moving average and 30% linear slope. Accuracy improves further once 3+ months are recorded."
        )
    else:
        # 3+ months: confidence scales with months (up to 6) and inverse of coefficient of variation
        depth_bonus = min(20, (num_months - 2) * 5)
        stability_score = max(0, min(30, int(round((1.0 - min(cv, 1.0)) * 30))))
        confidence = max(45, min(94, 45 + depth_bonus + stability_score))
        data_status = "sufficient"
        has_sufficient = True
        direction = "upward" if slope > 25 else ("downward" if slope < -25 else "stable")
        explanation = (
            f"Calculated from {num_months} months of expense history ({len(expenses)} transactions). "
            f"Your monthly spending trend is {direction} ({slope:+.2f}/mo) with a volatility index (CV) of {cv:.2f}."
        )

    confidence_label = (
        "High Confidence" if confidence >= 75 else ("Moderate Confidence" if confidence >= 50 else "Low Confidence")
    )

    margin = std_dev * 0.8 if std_dev > 0 else predicted_total * 0.15
    predicted_low = round(max(0.0, predicted_total - margin), 2)
    predicted_high = round(predicted_total + margin, 2)

    # Category-wise predictions
    category_predictions = []
    for cat, month_map in cat_monthly.items():
        series = [round(month_map.get(m, 0.0), 2) for m in sorted_months]
        cat_wma = _weighted_moving_average(series)
        cat_slope = _linear_slope(series) if num_months >= 2 else 0.0
        cat_pred = round(max(0.0, 0.75 * cat_wma + 0.25 * max(0.0, series[-1] + cat_slope * 0.5)), 2)
        avg_val = round(_mean(series), 2)
        change_pct = round(((cat_pred - avg_val) / avg_val) * 100, 1) if avg_val > 0 else 0.0
        category_predictions.append({
            "category": cat,
            "historical_avg": avg_val,
            "last_month": series[-1],
            "predicted_amount": cat_pred,
            "trend_slope": round(cat_slope, 2),
            "change_vs_avg_pct": change_pct,
        })
    category_predictions.sort(key=lambda c: c["predicted_amount"], reverse=True)

    # Spending pattern analysis
    weekday_totals = [float(t.amount) for t in expenses if t.transaction_date.weekday() < 5]
    weekend_totals = [float(t.amount) for t in expenses if t.transaction_date.weekday() >= 5]
    patterns = []
    if weekday_totals or weekend_totals:
        wd_avg = round(_mean(weekday_totals), 2)
        we_avg = round(_mean(weekend_totals), 2)
        if we_avg > wd_avg * 1.2 and weekend_totals:
            patterns.append({
                "title": "Higher Weekend Spending",
                "detail": f"Average weekend transaction ({we_avg:.2f}) is {round((we_avg / max(wd_avg, 1) - 1) * 100, 1)}% higher than weekday transactions ({wd_avg:.2f}).",
                "impact": "medium",
            })
        elif wd_avg > 0:
            patterns.append({
                "title": "Weekday vs Weekend Cadence",
                "detail": f"Weekday transactions average {wd_avg:.2f} vs {we_avg:.2f} on weekends across {len(expenses)} entries.",
                "impact": "low",
            })

    if category_predictions:
        top_cat = category_predictions[0]
        share = round((top_cat["predicted_amount"] / max(predicted_total, 1)) * 100, 1)
        patterns.append({
            "title": f"Top Cost Driver: {top_cat['category']}",
            "detail": f"{top_cat['category']} accounts for ~{share}% of projected spending ({top_cat['predicted_amount']:.2f}).",
            "impact": "high" if share >= 35 else "medium",
        })

    growing_cats = [c for c in category_predictions if c["change_vs_avg_pct"] >= 10 and c["predicted_amount"] > 20]
    if growing_cats:
        fastest = max(growing_cats, key=lambda c: c["change_vs_avg_pct"])
        patterns.append({
            "title": f"Rising Trend in {fastest['category']}",
            "detail": f"Projected {fastest['change_vs_avg_pct']:+.1f}% above historical monthly average ({fastest['historical_avg']:.2f}).",
            "impact": "high",
        })

    # Payment method concentration
    method_totals: dict[str, float] = defaultdict(float)
    for t in expenses:
        method_totals[t.payment_method] += float(t.amount)
    if method_totals:
        top_method, top_m_val = max(method_totals.items(), key=lambda x: x[1])
        total_exp = sum(method_totals.values())
        patterns.append({
            "title": f"Primary Payment Method: {top_method}",
            "detail": f"{round((top_m_val / max(total_exp, 1)) * 100, 1)}% of total expenses flow through {top_method}.",
            "impact": "low",
        })

    unusual = detect_unusual_expenses(expenses)

    # Actionable savings recommendations grounded in budgets & category trends
    recommendations = []
    current_budgets = Budget.query.filter_by(user_id=user_id, month=today.month, year=today.year).all()
    budget_map = {b.category: float(b.limit_amount) for b in current_budgets}

    for cp in category_predictions:
        cat = cp["category"]
        pred = cp["predicted_amount"]
        if cat in budget_map and pred > budget_map[cat]:
            overage = round(pred - budget_map[cat], 2)
            recommendations.append({
                "category": cat,
                "potential_monthly_savings": overage,
                "priority": "high",
                "recommendation": f"Projected {cat} spend ({pred:.2f}) exceeds your current budget ({budget_map[cat]:.2f}). Trimming discretionary items saves ~{overage:.2f}/mo.",
            })
        elif cp["change_vs_avg_pct"] >= 12 and pred > 50:
            trim = round(pred - cp["historical_avg"], 2)
            recommendations.append({
                "category": cat,
                "potential_monthly_savings": max(0.0, trim),
                "priority": "medium",
                "recommendation": f"Reverting {cat} back to your historical average ({cp['historical_avg']:.2f}) would save ~{max(0.0, trim):.2f}/mo.",
            })

    discretionary_cats = {"Food & Dining", "Entertainment", "Shopping"}
    for cp in category_predictions:
        if cp["category"] in discretionary_cats and cp["predicted_amount"] >= 100:
            if not any(r["category"] == cp["category"] for r in recommendations):
                ten_pct = round(cp["predicted_amount"] * 0.10, 2)
                recommendations.append({
                    "category": cp["category"],
                    "potential_monthly_savings": ten_pct,
                    "priority": "low",
                    "recommendation": f"A 10% optimization in {cp['category']} adds {ten_pct:.2f}/mo toward your savings goals.",
                })

    if active_recurring_monthly > 0:
        recommendations.append({
            "category": "Recurring Commitments",
            "potential_monthly_savings": round(active_recurring_monthly * 0.05, 2),
            "priority": "low",
            "recommendation": f"You have {active_recurring_monthly:.2f}/mo in active recurring payments. Auditing unused subscriptions could unlock ~{active_recurring_monthly * 0.05:.2f}/mo.",
        })

    monthly_history = [
        {
            "month": m,
            "actual_expense": round(monthly_totals[m], 2),
            "actual_income": round(monthly_income.get(m, 0.0), 2),
        }
        for m in sorted_months[-12:]
    ]

    return {
        "target_month": target_month_label,
        "has_sufficient_data": has_sufficient,
        "data_status": data_status,
        "months_of_history": num_months,
        "transaction_count": len(expenses),
        "predicted_total_expense": predicted_total,
        "predicted_range": {"low": predicted_low, "high": predicted_high},
        "active_recurring_baseline": round(active_recurring_monthly, 2),
        "confidence_score": confidence,
        "confidence_label": confidence_label,
        "methodology": "Weighted Moving Average (70%) + Linear Trend Regression (30%)",
        "explanation": explanation,
        "monthly_history": monthly_history,
        "category_predictions": category_predictions,
        "spending_patterns": patterns,
        "unusual_expenses": unusual,
        "savings_recommendations": recommendations[:6],
    }
