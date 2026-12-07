import re
from datetime import date, datetime

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

SUPPORTED_CURRENCIES = {"USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"}
SUPPORTED_DATE_FORMATS = {"YYYY-MM-DD", "MM/DD/YYYY", "DD/MM/YYYY", "DD MMM YYYY"}
SUPPORTED_THEMES = {"charcoal-emerald", "forest-gold", "obsidian-cream"}
SUPPORTED_PAYMENT_METHODS = {
    "Bank Transfer",
    "Debit Card",
    "Credit Card",
    "Cash",
    "Digital Wallet",
    "UPI",
    "Check",
}
INCOME_CATEGORIES = {"Salary", "Freelancing", "Business", "Investments", "Other"}
RECURRING_FREQUENCIES = {"weekly", "monthly", "quarterly", "yearly"}
RECURRING_TYPES = {
    "Monthly Rent",
    "Electricity Bill",
    "Internet Bill",
    "Subscription",
    "Loan Payment",
    "Custom",
}


def validate_email(email: str) -> tuple[bool, str]:
    if not email or not isinstance(email, str):
        return False, "Email is required."
    cleaned = email.strip().lower()
    if len(cleaned) > 255 or not EMAIL_REGEX.match(cleaned):
        return False, "Please enter a valid email address."
    return True, cleaned


def validate_password(password: str) -> tuple[bool, str]:
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter."
    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter."
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number."
    return True, ""


def parse_positive_amount(value, field_name: str = "Amount") -> tuple[bool, float | str]:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return False, f"{field_name} must be a valid number."
    if num <= 0:
        return False, f"{field_name} must be greater than zero."
    if num > 1_000_000_000:
        return False, f"{field_name} exceeds maximum allowed limit."
    return True, round(num, 2)


def parse_non_negative_amount(value, field_name: str = "Amount") -> tuple[bool, float | str]:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return False, f"{field_name} must be a valid number."
    if num < 0:
        return False, f"{field_name} cannot be negative."
    if num > 1_000_000_000:
        return False, f"{field_name} exceeds maximum allowed limit."
    return True, round(num, 2)


def parse_iso_date(value, field_name: str = "Date") -> tuple[bool, date | str]:
    if not value:
        return False, f"{field_name} is required."
    if isinstance(value, date) and not isinstance(value, datetime):
        return True, value
    try:
        parsed = datetime.strptime(str(value).strip()[:10], "%Y-%m-%d").date()
        return True, parsed
    except ValueError:
        return False, f"{field_name} must be in YYYY-MM-DD format."
