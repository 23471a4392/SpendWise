from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_calendar_ics_export(client):
    token, _ = register_and_login(client, email="ics_user@spendwise.test")
    headers = auth_headers(token)

    due = (date.today() + timedelta(days=5)).isoformat()
    client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Cloud Hosting",
            "payment_type": "Subscription",
            "category": "Utilities",
            "amount": 25.0,
            "frequency": "monthly",
            "next_due_date": due,
        },
    )

    res = client.get("/api/calendar/export.ics", headers=headers)
    assert res.status_code == 200
    assert "text/calendar" in res.content_type
    text = res.data.decode("utf-8")
    assert "BEGIN:VCALENDAR" in text
    assert "BEGIN:VEVENT" in text
    assert "Bill Due: Cloud Hosting" in text
    assert "END:VCALENDAR" in text
