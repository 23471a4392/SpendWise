import re
from collections import defaultdict
from datetime import date
from models.finance import RecurringPayment, Transaction


def normalize_merchant_name(description: str, category: str) -> str:
    raw = (description or "").strip()
    if not raw:
        return category or "Unspecified Payee"
    # Strip trailing invoice/reference numbers or common prefixes
    cleaned = re.sub(r"\s*#\d+.*$", "", raw).strip()
    cleaned = re.sub(r"^(POS|ACH|CARD|PURCHASE|RECURRING PAYMENT:)\s*", "", cleaned, flags=re.IGNORECASE).strip()
    return (cleaned or raw)[:80]


def compute_merchant_analytics(
    user_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str = "",
    search: str = "",
) -> dict:
    query = Transaction.query.filter(Transaction.user_id == user_id, Transaction.type == "expense")
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)
    if category:
        query = query.filter(Transaction.category == category)

    expenses = query.order_by(Transaction.transaction_date.desc(), Transaction.id.desc()).all()

    active_recurring_titles = {
        rp.title.strip().lower()
        for rp in RecurringPayment.query.filter_by(user_id=user_id, is_active=True).all()
    }

    merchant_stats = defaultdict(
        lambda: {
            "total_spent": 0.0,
            "tx_count": 0,
            "categories": defaultdict(float),
            "months": set(),
            "last_date": None,
            "first_date": None,
            "transactions": [],
        }
    )

    search_lower = (search or "").strip().lower()
    total_spend = 0.0
    total_tx_count = 0

    for tx in expenses:
        m_name = normalize_merchant_name(tx.description, tx.category)
        if search_lower and search_lower not in m_name.lower() and search_lower not in tx.category.lower():
            continue

        amt = float(tx.amount)
        total_spend += amt
        total_tx_count += 1

        st = merchant_stats[m_name]
        st["total_spent"] += amt
        st["tx_count"] += 1
        st["categories"][tx.category] += amt
        st["months"].add(tx.transaction_date.strftime("%Y-%m"))
        if st["last_date"] is None or tx.transaction_date > st["last_date"]:
            st["last_date"] = tx.transaction_date
        if st["first_date"] is None or tx.transaction_date < st["first_date"]:
            st["first_date"] = tx.transaction_date
        st["transactions"].append(tx.to_dict())

    merchants = []
    category_merchant_map = defaultdict(lambda: {"total_spent": 0.0, "merchant_count": 0})

    for m_name, st in merchant_stats.items():
        spent = round(st["total_spent"], 2)
        cnt = st["tx_count"]
        primary_cat = max(st["categories"].items(), key=lambda x: x[1])[0] if st["categories"] else "Miscellaneous"
        is_recurring = (
            len(st["months"]) >= 2
            or any(rt in m_name.lower() for rt in active_recurring_titles)
            or any(t.get("recurring_payment_id") for t in st["transactions"])
        )
        share_pct = round((spent / total_spend) * 100, 1) if total_spend > 0 else 0.0

        category_merchant_map[primary_cat]["total_spent"] += spent
        category_merchant_map[primary_cat]["merchant_count"] += 1

        merchants.append({
            "merchant": m_name,
            "primary_category": primary_cat,
            "total_spent": spent,
            "tx_count": cnt,
            "average_ticket": round(spent / cnt, 2) if cnt > 0 else 0.0,
            "share_pct": share_pct,
            "active_months": len(st["months"]),
            "is_recurring": is_recurring,
            "first_date": st["first_date"].isoformat() if st["first_date"] else None,
            "last_date": st["last_date"].isoformat() if st["last_date"] else None,
            "transactions": st["transactions"][:25],
        })

    merchants.sort(key=lambda m: m["total_spent"], reverse=True)
    top_merchants = merchants[:10]

    # Monthly trend for top 5 merchants
    top_5_names = [m["merchant"] for m in merchants[:5]]
    month_buckets = defaultdict(lambda: {name: 0.0 for name in top_5_names})
    for m in merchants[:5]:
        for tx in m["transactions"]:
            ym = str(tx["transaction_date"])[:7]
            month_buckets[ym][m["merchant"]] += float(tx["amount"])

    monthly_trends = []
    for ym in sorted(month_buckets.keys()):
        row = {"month": ym}
        for name in top_5_names:
            row[name] = round(month_buckets[ym][name], 2)
        monthly_trends.append(row)

    category_breakdown = [
        {
            "category": cat,
            "total_spent": round(info["total_spent"], 2),
            "merchant_count": info["merchant_count"],
        }
        for cat, info in sorted(category_merchant_map.items(), key=lambda x: x[1]["total_spent"], reverse=True)
    ]

    return {
        "summary": {
            "unique_merchants": len(merchants),
            "total_spent": round(total_spend, 2),
            "total_transactions": total_tx_count,
            "recurring_merchants": sum(1 for m in merchants if m["is_recurring"]),
            "top_merchant": merchants[0]["merchant"] if merchants else None,
            "top_merchant_spend": merchants[0]["total_spent"] if merchants else 0.0,
        },
        "top_merchants": top_merchants,
        "merchants": merchants,
        "top_merchant_names": top_5_names,
        "monthly_trends": monthly_trends,
        "category_breakdown": category_breakdown,
    }
