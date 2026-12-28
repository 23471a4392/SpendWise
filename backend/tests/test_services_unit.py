from datetime import date, timedelta
from types import SimpleNamespace
from services.finance_calc import add_months, advance_due_date, calculate_emi, calculate_payment_split
from services.forecast_service import _linear_slope, _weighted_moving_average, detect_unusual_expenses
from services.report_service import generate_analytics_pdf, generate_transactions_csv
from utils.validators import parse_iso_date, parse_positive_amount, validate_email, validate_password


def test_validators_edge_cases():
    ok_e, cleaned = validate_email("  Alice.Smith@Example.COM  ")
    assert ok_e and cleaned == "alice.smith@example.com"
    assert validate_email("invalid-email")[0] is False

    assert validate_password("StrongPass1")[0] is True
    assert validate_password("weak")[0] is False
    assert validate_password("nouppercase1")[0] is False

    assert parse_positive_amount("123.456")[1] == 123.46
    assert parse_positive_amount(0)[0] is False
    assert parse_positive_amount(-10)[0] is False

    ok_d, d_val = parse_iso_date("2026-12-28")
    assert ok_d and d_val == date(2026, 12, 28)
    assert parse_iso_date("28/12/2026")[0] is False


def test_finance_calc_dates_emi_and_amortization():
    # Month-end clamping (Jan 31 + 1 month = Feb 28 in non-leap 2026)
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert advance_due_date(date(2026, 1, 15), "weekly") == date(2026, 1, 22)
    assert advance_due_date(date(2026, 1, 15), "quarterly") == date(2026, 4, 15)
    assert advance_due_date(date(2026, 1, 15), "yearly") == date(2027, 1, 15)

    # Zero-interest EMI
    assert calculate_emi(1200, 0.0, 12) == 100.0
    # Payoff split when payment >= remaining + interest
    interest, principal, rem = calculate_payment_split(500.0, 12.0, 600.0)
    assert interest == 5.0
    assert principal == 500.0
    assert rem == 0.0


def test_forecast_helpers_and_outlier_detection():
    assert _linear_slope([100, 200, 300]) == 100.0
    assert round(_weighted_moving_average([100, 200, 300]), 2) == 233.33

    base_day = date(2026, 10, 1)
    txs = [
        SimpleNamespace(id=1, category="Food", subcategory="", description="Lunch", amount=20.0, transaction_date=base_day),
        SimpleNamespace(id=2, category="Food", subcategory="", description="Dinner", amount=22.0, transaction_date=base_day + timedelta(days=1)),
        SimpleNamespace(id=3, category="Food", subcategory="", description="Coffee", amount=18.0, transaction_date=base_day + timedelta(days=2)),
        SimpleNamespace(id=4, category="Food", subcategory="", description="Catering Event", amount=450.0, transaction_date=base_day + timedelta(days=3)),
    ]
    outliers = detect_unusual_expenses(txs)
    assert len(outliers) == 1
    assert outliers[0]["transaction_id"] == 4


def test_report_service_csv_and_pdf_bytes():
    txs = [
        SimpleNamespace(
            id=1,
            transaction_date=date(2026, 12, 1),
            type="income",
            category="Salary",
            subcategory="Base Pay",
            amount=5000.0,
            payment_method="Bank Transfer",
            description="December Pay",
        ),
        SimpleNamespace(
            id=2,
            transaction_date=date(2026, 12, 2),
            type="expense",
            category="Housing",
            subcategory="Rent",
            amount=1500.0,
            payment_method="Bank Transfer",
            description="Monthly Rent",
        ),
    ]
    csv_out = generate_transactions_csv(txs, currency="USD")
    assert "December Pay" in csv_out
    assert "Amount (USD)" in csv_out

    pdf_out = generate_analytics_pdf(
        user_name="Test User",
        currency="USD",
        period_label="2026-12",
        summary={"total_income": 5000, "total_expense": 1500, "net_savings": 3500, "savings_rate": 70.0, "transaction_count": 2},
        category_rows=[{"category": "Housing", "amount": 1500.0, "share_pct": 100.0}],
        budget_rows=[{"category": "Housing", "limit_amount": 1600.0, "spent_amount": 1500.0, "utilization_pct": 93.8}],
        transactions=txs,
    )
    assert pdf_out.startswith(b"%PDF")
    assert len(pdf_out) > 1000
