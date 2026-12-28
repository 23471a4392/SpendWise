from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_notification_preferences_and_weekly_digest(client):
    token, user = register_and_login(client, email="digest@spendwise.test")
    today = date.today()

    # Update preferences
    put_res = client.put(
        "/api/notifications/preferences",
        headers=auth_headers(token),
        json={"weekly_digest_enabled": True, "digest_day": "Friday", "email_alerts_enabled": False},
    )
    assert put_res.status_code == 200
    prefs = put_res.get_json()["preferences"]
    assert prefs["digest_day"] == "Friday"
    assert prefs["email_alerts_enabled"] is False

    # Seed recent transaction + upcoming bill
    client.post(
        "/api/transactions",
        headers=auth_headers(token),
        json={"type": "expense", "category": "Food & Dining", "amount": 64.5, "transaction_date": today.isoformat(), "payment_method": "Debit Card"},
    )
    client.post(
        "/api/recurring",
        headers=auth_headers(token),
        json={"title": "Cloud Backup", "payment_type": "Subscription", "category": "Utilities", "amount": 12.0, "frequency": "monthly", "next_due_date": (today + timedelta(days=2)).isoformat()},
    )

    dig_res = client.post("/api/notifications/digest-preview", headers=auth_headers(token))
    assert dig_res.status_code == 200
    digest = dig_res.get_json()["digest"]
    assert digest["recipient"] == user["email"]
    assert digest["weekly_expense"] == 64.5
    assert digest["upcoming_bills_count"] == 1
