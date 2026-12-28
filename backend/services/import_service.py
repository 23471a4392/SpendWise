import csv
import io
from datetime import datetime
from models.finance import Transaction

CATEGORY_KEYWORDS = {
    "Food & Dining": ("grocery", "groceries", "restaurant", "cafe", "coffee", "uber eats", "doordash", "starbucks", "bakery", "dining"),
    "Transportation": ("uber", "lyft", "fuel", "gas", "shell", "chevron", "transit", "metro", "parking", "airline"),
    "Utilities": ("electric", "water", "internet", "comcast", "verizon", "at&t", "utility", "power", "gas bill"),
    "Housing": ("rent", "mortgage", "hoa", "property", "apartment"),
    "Healthcare": ("pharmacy", "cvs", "walgreens", "hospital", "clinic", "dental", "medical"),
    "Entertainment": ("netflix", "spotify", "hulu", "cinema", "movie", "steam", "concert"),
    "Shopping": ("amazon", "target", "walmart", "apple", "ikea", "clothing", "mall"),
    "Salary": ("payroll", "salary", "direct deposit", "employer", "paycheck"),
    "Freelancing": ("stripe", "upwork", "fiverr", "invoice", "consulting", "client payment"),
    "Investments": ("dividend", "vanguard", "fidelity", "schwab", "interest"),
}

DATE_PATTERNS = ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y", "%b %d, %Y")


def _parse_flexible_date(raw: str):
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    for fmt in DATE_PATTERNS:
        try:
            return datetime.strptime(cleaned[:20], fmt).date()
        except ValueError:
            continue
    return None


def _parse_amount(raw: str) -> float | None:
    if raw is None:
        return None
    cleaned = str(raw).strip().replace(",", "").replace("$", "").replace("€", "").replace("£", "").replace("₹", "")
    if not cleaned:
        return None
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def infer_category(description: str, tx_type: str) -> str:
    desc_lower = (description or "").lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in desc_lower for kw in keywords):
            if tx_type == "income" and category in {"Salary", "Freelancing", "Investments"}:
                return category
            if tx_type == "expense" and category not in {"Salary", "Freelancing", "Investments"}:
                return category
    return "Other" if tx_type == "income" else "Miscellaneous"


def parse_csv_statement(user_id: int, csv_text: str, default_payment_method: str = "Bank Transfer") -> dict:
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing a header row.")

    headers_lower = {h.strip().lower(): h for h in reader.fieldnames if h}

    def pick(row: dict, candidates: tuple[str, ...]) -> str:
        for c in candidates:
            if c in headers_lower:
                return str(row.get(headers_lower[c], "") or "").strip()
        return ""

    existing_keys = set()
    for existing_tx in Transaction.query.filter_by(user_id=user_id).all():
        existing_keys.add((
            existing_tx.transaction_date.isoformat(),
            round(float(existing_tx.amount), 2),
            (existing_tx.description or "").strip().lower(),
        ))

    parsed_rows = []
    skipped_rows = []

    for idx, row in enumerate(reader, start=2):
        raw_date = pick(row, ("date", "transaction_date", "posted date", "posting date"))
        parsed_date = _parse_flexible_date(raw_date)
        if not parsed_date:
            skipped_rows.append({"line": idx, "reason": f"Unrecognized date '{raw_date}'"})
            continue

        raw_amount = pick(row, ("amount", "value", "total"))
        debit_val = _parse_amount(pick(row, ("debit", "withdrawal", "outflow")))
        credit_val = _parse_amount(pick(row, ("credit", "deposit", "inflow")))

        tx_type = pick(row, ("type", "transaction_type")).lower()
        amount_val = _parse_amount(raw_amount)

        if amount_val is not None:
            if tx_type not in ("income", "expense"):
                tx_type = "income" if amount_val > 0 and pick(row, ("type",)) == "" and amount_val >= 0 and "-" not in raw_amount else "expense"
                if "-" in raw_amount or "(" in raw_amount:
                    tx_type = "expense"
            amount_abs = abs(amount_val)
        elif credit_val and credit_val > 0:
            tx_type = "income"
            amount_abs = abs(credit_val)
        elif debit_val and debit_val > 0:
            tx_type = "expense"
            amount_abs = abs(debit_val)
        else:
            skipped_rows.append({"line": idx, "reason": "Missing or invalid amount"})
            continue

        if amount_abs <= 0:
            skipped_rows.append({"line": idx, "reason": "Amount must be greater than zero"})
            continue

        description = pick(row, ("description", "memo", "merchant", "payee", "narration"))[:255]
        category = pick(row, ("category",))[:80] or infer_category(description, tx_type)
        subcategory = pick(row, ("subcategory",))[:80]
        payment_method = pick(row, ("payment_method", "method", "account"))[:50] or default_payment_method

        dup_key = (parsed_date.isoformat(), round(amount_abs, 2), description.strip().lower())
        is_duplicate = dup_key in existing_keys

        parsed_rows.append({
            "line": idx,
            "type": tx_type,
            "category": category,
            "subcategory": subcategory,
            "amount": round(amount_abs, 2),
            "transaction_date": parsed_date.isoformat(),
            "payment_method": payment_method,
            "description": description,
            "is_duplicate": is_duplicate,
        })

    return {
        "rows": parsed_rows,
        "skipped": skipped_rows,
        "total_parsed": len(parsed_rows),
        "duplicate_count": sum(1 for r in parsed_rows if r["is_duplicate"]),
        "skipped_count": len(skipped_rows),
    }
