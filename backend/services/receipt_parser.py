import re
from datetime import datetime

_CATEGORY_KEYWORDS = {
    "Groceries": ("whole foods", "trader joe", "walmart", "kroger", "aldi", "supermarket", "grocery", "mart", "fresh"),
    "Dining": ("cafe", "coffee", "starbucks", "restaurant", "bistro", "pizza", "burger", "kitchen", "grill", "diner"),
    "Transport": ("uber", "lyft", "shell", "chevron", "exxon", "fuel", "gas", "parking", "metro", "transit", "airline"),
    "Utilities": ("electric", "water", "power", "internet", "comcast", "verizon", "at&t", "utility", "broadband"),
    "Healthcare": ("pharmacy", "cvs", "walgreens", "clinic", "hospital", "dental", "medical", "health"),
    "Shopping": ("amazon", "target", "best buy", "apple store", "ikea", "mall", "retail"),
    "Entertainment": ("cinema", "movie", "theater", "netflix", "spotify", "ticket", "concert"),
}

_TOTAL_PATTERNS = [
    re.compile(r"(?:grand\s+total|amount\s+due|balance\s+due|total\s+due|total)\s*[:\-]?\s*[$₹€£]?\s*(\d{1,6}(?:,\d{3})*(?:\.\d{2})?)", re.I),
    re.compile(r"[$₹€£]\s*(\d{1,6}(?:,\d{3})*\.\d{2})"),
]

_TAX_PATTERN = re.compile(r"(?:sales\s+tax|tax|gst|vat)\s*[:\-]?\s*[$₹€£]?\s*(\d{1,5}(?:,\d{3})*(?:\.\d{2})?)", re.I)

_DATE_PATTERNS = [
    (re.compile(r"\b(\d{4}-\d{2}-\d{2})\b"), "%Y-%m-%d"),
    (re.compile(r"\b(\d{2}/\d{2}/\d{4})\b"), "%m/%d/%Y"),
    (re.compile(r"\b(\d{2}-\d{2}-\d{4})\b"), "%d-%m-%Y"),
]


def parse_receipt_text(raw_text: str) -> dict:
    """Extract merchant, total amount, tax, date, and category from raw receipt text."""
    text = (raw_text or "").strip()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    merchant = ""
    for ln in lines[:4]:
        if not re.search(r"receipt|invoice|tel:|phone|date|thank you|\d{3}[-.\s]\d{3}", ln, re.I):
            merchant = ln[:80]
            break
    if not merchant and lines:
        merchant = lines[0][:80]

    amount = None
    for pat in _TOTAL_PATTERNS:
        matches = pat.findall(text)
        if matches:
            cleaned = [float(m.replace(",", "")) for m in matches]
            amount = round(max(cleaned), 2)
            break

    tax_amount = None
    tax_match = _TAX_PATTERN.search(text)
    if tax_match:
        tax_amount = round(float(tax_match.group(1).replace(",", "")), 2)

    extracted_date = None
    for pat, fmt in _DATE_PATTERNS:
        m = pat.search(text)
        if m:
            try:
                extracted_date = datetime.strptime(m.group(1), fmt).date().isoformat()
                break
            except ValueError:
                continue

    lower_text = text.lower()
    suggested_category = "Other"
    for cat, keywords in _CATEGORY_KEYWORDS.items():
        if any(kw in lower_text for kw in keywords):
            suggested_category = cat
            break

    score = sum([bool(merchant), amount is not None, extracted_date is not None])
    confidence = "high" if score == 3 else ("medium" if score == 2 else "low")

    return {
        "merchant": merchant,
        "amount": amount,
        "tax_amount": tax_amount,
        "transaction_date": extracted_date,
        "suggested_category": suggested_category,
        "confidence": confidence,
        "description": f"{merchant} (Receipt)" if merchant else "Scanned Receipt",
    }
