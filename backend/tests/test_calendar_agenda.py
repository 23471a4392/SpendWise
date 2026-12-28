from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_calendar_upcoming_agenda_api(client):
    token, _ = register_and_login(client, email="agenda@spendwise.test")
    headers = auth_headers(token)

    soon = (date.today() + timedelta(days=3)).isoformat()
    later = (date.today() + timedelta(days=20)).isoformat()

    client.post(
        "/api/recurring",
        headers=headers,
        json={"title": "Mobile Plan", "payment_type": "Subscription", "category": "Utilities", "amount": 35, "frequency": "monthly", "next_due_date": soon},
    )
    client.post(
        "/api/goals",
        headers=headers,
        json={"title": "Vacation", "target_amount": 1000, "current_amount": 400, "deadline": soon},
    )
    client.post(
        "/api/recurring",
        headers=headers,
        json={"title": "Far Bill", "payment_type": "Custom", "category": "Other", "amount": 90, "frequency": "monthly", "next_due_date": later},
    )

    res = client.get("/api/calendar/agenda?days=7", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data["event_count"] == 2
    kinds = {e["kind"] for e in data["events"]}
    assert kinds == {"recurring_bill", "goal_deadline"}

    bad = client.get("/api/calendar/agenda?days=120", headers=headers)
    assert bad.status_code == 400
