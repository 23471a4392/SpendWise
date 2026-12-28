from extensions import db
from models.system import Notification
from tests.conftest import auth_headers, register_and_login


def test_clear_read_notifications_preserves_unread(client):
    token, user = register_and_login(client, email="notifclean@spendwise.test")
    headers = auth_headers(token)

    with client.application.app_context():
        db.session.add(Notification(user_id=user["id"], type="budget_alert", title="Old Alert", message="Read", is_read=True))
        db.session.add(Notification(user_id=user["id"], type="loan_due", title="New Alert", message="Unread", is_read=False))
        db.session.commit()

    res = client.delete("/api/notifications/clear-read", headers=headers)
    assert res.status_code == 200
    assert res.get_json()["deleted_count"] == 1

    ls = client.get("/api/notifications", headers=headers)
    assert ls.status_code == 200
    titles = [n["title"] for n in ls.get_json()["notifications"]]
    assert "Old Alert" not in titles
    assert "New Alert" in titles
