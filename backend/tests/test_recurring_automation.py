from datetime import date, timedelta
from tests.conftest import auth_headers, register_and_login


def test_process_due_recurring_bills(client):
    token, _ = register_and_login(client, email="autopost@spendwise.test")
    headers = auth_headers(token)

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    next_month = (date.today() + timedelta(days=30)).isoformat()

    r1 = client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Fiber Internet",
            "payment_type": "Internet Bill",
            "category": "Utilities",
            "amount": 60,
            "frequency": "monthly",
            "next_due_date": yesterday,
        },
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/recurring",
        headers=headers,
        json={
            "title": "Future Rent",
            "payment_type": "Monthly Rent",
            "category": "Housing",
            "amount": 1200,
            "frequency": "monthly",
            "next_due_date": next_month,
        },
    )
    assert r2.status_code == 201

    proc = client.post("/api/recurring/process-due", headers=headers, json={})
    assert proc.status_code == 200
    body = proc.get_json()
    assert body["processed_count"] == 1
    assert body["processed_items"][0]["title"] == "Fiber Internet"

    # Running again immediately should process 0 since due date advanced
    proc2 = client.post("/api/recurring/process-due", headers=headers, json={})
    assert proc2.status_code == 200
    assert proc2.get_json()["processed_count"] == 0
