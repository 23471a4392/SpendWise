from extensions import db
from models.system import Notification
from tests.conftest import auth_headers, register_and_login


def test_notifications_summary_counts_by_type(client):
    token, user = register_and_login(client, email="nsum@spendwise.test")
    with client.application.app_context():
        db.session.add(Notification(user_id=user["id"], type="budget_alert", title="A", message="m", is_read=False))
        db.session.add(Notification(user_id=user["id"], type="budget_alert", title="B", message="m", is_read=True))
        db.session.add(Notification(user_id=user["id"], type="loan_due", title="C", message="m", is_read=False))
        db.session.commit()

    res = client.get("/api/notifications/summary", headers=auth_headers(token))
    assert res.status_code == 200
    data = res.get_json()
    assert data["total"] == 3
    assert data["unread"] == 2
    assert data["by_type"]["budget_alert"] == {"total": 2, "unread": 1}
    assert data["by_type"]["loan_due"] == {"total": 1, "unread": 1}
