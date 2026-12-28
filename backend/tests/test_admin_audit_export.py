from extensions import db
from models.user import User
from tests.conftest import auth_headers, register_and_login


def test_admin_audit_log_csv_export_and_rbac(client):
    user_token, _ = register_and_login(client, email="regular_audit@spendwise.test")
    denied = client.get("/api/admin/audit-logs/export", headers=auth_headers(user_token))
    assert denied.status_code == 403

    admin_token, admin_user = register_and_login(client, email="admin_audit@spendwise.test")
    with client.application.app_context():
        u = db.session.get(User, admin_user["id"])
        u.role = "admin"
        db.session.commit()

    res = client.get("/api/admin/audit-logs/export", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert "text/csv" in res.content_type
    csv_text = res.data.decode("utf-8")
    assert "id,user_id,action,details,created_at" in csv_text
