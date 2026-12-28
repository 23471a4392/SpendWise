from collections import defaultdict
from datetime import date
from sqlalchemy import extract
from models.finance import Transaction

# Progressive federal-style brackets (configurable/transparent baseline)
TAX_BRACKETS = {
    "single": [
        (11600, 0.10),
        (47150, 0.12),
        (100525, 0.22),
        (191950, 0.24),
        (243725, 0.32),
        (609350, 0.35),
        (float("inf"), 0.37),
    ],
    "married_joint": [
        (23200, 0.10),
        (94300, 0.12),
        (201050, 0.22),
        (383900, 0.24),
        (487450, 0.32),
        (731200, 0.35),
        (float("inf"), 0.37),
    ],
    "head_of_household": [
        (16550, 0.10),
        (63100, 0.12),
        (100500, 0.22),
        (191950, 0.24),
        (243700, 0.32),
        (609350, 0.35),
        (float("inf"), 0.37),
    ],
}

STANDARD_DEDUCTIONS = {
    "single": 14600.0,
    "married_joint": 29200.0,
    "head_of_household": 21900.0,
}

DEDUCTIBLE_CATEGORIES = {
    "Healthcare": ("Medical & Healthcare", 1.0),
    "Education": ("Education & Professional Learning", 1.0),
    "Business": ("Business Operating Expenses", 1.0),
    "Housing": ("Mortgage Interest / Home Office (Est. 30%)", 0.30),
    "Miscellaneous": ("Charitable Donations / Misc Deductible", 0.50),
}


def compute_progressive_tax(taxable_income: float, filing_status: str) -> tuple[float, float, list[dict]]:
    if taxable_income <= 0:
        return 0.0, 0.0, []

    brackets = TAX_BRACKETS.get(filing_status, TAX_BRACKETS["single"])
    remaining = taxable_income
    prev_cap = 0.0
    total_tax = 0.0
    marginal_rate = 0.0
    breakdown = []

    for cap, rate in brackets:
        if remaining <= 0:
            break
        span = (cap - prev_cap) if cap != float("inf") else remaining
        taxable_in_band = min(remaining, span)
        tax_in_band = round(taxable_in_band * rate, 2)
        total_tax += tax_in_band
        marginal_rate = rate * 100.0
        breakdown.append({
            "bracket_label": f"{int(rate * 100)}%" + (f" (up to {int(cap):,})" if cap != float("inf") else " (top)"),
            "rate_pct": round(rate * 100.0, 1),
            "taxable_in_band": round(taxable_in_band, 2),
            "tax_amount": tax_in_band,
        })
        remaining -= taxable_in_band
        prev_cap = cap

    return round(total_tax, 2), round(marginal_rate, 1), breakdown


def estimate_annual_tax(user_id: int, year: int | None = None, filing_status: str = "single") -> dict:
    target_year = year or date.today().year
    status = filing_status if filing_status in TAX_BRACKETS else "single"

    txs = Transaction.query.filter(
        Transaction.user_id == user_id,
        extract("year", Transaction.transaction_date) == target_year,
    ).all()

    income_by_cat = defaultdict(float)
    deductible_by_cat = defaultdict(float)
    gross_income = 0.0
    total_expenses = 0.0

    for tx in txs:
        amt = float(tx.amount)
        if tx.type == "income":
            gross_income += amt
            income_by_cat[tx.category] += amt
        else:
            total_expenses += amt
            if tx.category in DEDUCTIBLE_CATEGORIES:
                label, ratio = DEDUCTIBLE_CATEGORIES[tx.category]
                deductible_by_cat[label] += amt * ratio

    itemized_total = round(sum(deductible_by_cat.values()), 2)
    standard_ded = STANDARD_DEDUCTIONS[status]
    chosen_method = "itemized" if itemized_total > standard_ded else "standard"
    applied_deduction = max(standard_ded, itemized_total)
    taxable_income = round(max(0.0, gross_income - applied_deduction), 2)

    estimated_tax, marginal_rate, bracket_breakdown = compute_progressive_tax(taxable_income, status)
    effective_rate = round((estimated_tax / gross_income) * 100, 2) if gross_income > 0 else 0.0
    quarterly_payment = round(estimated_tax / 4.0, 2)

    deduction_items = [
        {"category": k, "deductible_amount": round(v, 2)}
        for k, v in sorted(deductible_by_cat.items(), key=lambda x: x[1], reverse=True)
    ]

    quarterly_schedule = [
        {"quarter": "Q1", "due_date": f"{target_year}-04-15", "estimated_amount": quarterly_payment},
        {"quarter": "Q2", "due_date": f"{target_year}-06-15", "estimated_amount": quarterly_payment},
        {"quarter": "Q3", "due_date": f"{target_year}-09-15", "estimated_amount": quarterly_payment},
        {"quarter": "Q4", "due_date": f"{target_year + 1}-01-15", "estimated_amount": quarterly_payment},
    ]

    return {
        "tax_year": target_year,
        "filing_status": status,
        "gross_income": round(gross_income, 2),
        "total_expenses": round(total_expenses, 2),
        "standard_deduction": standard_ded,
        "itemized_deductions": itemized_total,
        "recommended_deduction_method": chosen_method,
        "applied_deduction": round(applied_deduction, 2),
        "taxable_income": taxable_income,
        "estimated_annual_tax": estimated_tax,
        "effective_tax_rate_pct": effective_rate,
        "marginal_tax_rate_pct": marginal_rate,
        "estimated_quarterly_tax": quarterly_payment,
        "income_sources": [
            {"category": k, "amount": round(v, 2)}
            for k, v in sorted(income_by_cat.items(), key=lambda x: x[1], reverse=True)
        ],
        "deductible_categories": deduction_items,
        "bracket_breakdown": bracket_breakdown,
        "quarterly_schedule": quarterly_schedule,
    }
