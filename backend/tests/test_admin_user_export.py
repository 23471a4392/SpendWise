from extensions import db
from models.user import User
from tests.conftest import auth_headers, register_and_login


def test_admin_users_csv_export_and_rbac(client):
    user_token, _ = register_and_login(client, email="uexp_user@spendwise.test")
    assert client.get("/api/admin/users/export", headers=auth_headers(user_token)).status_code == 403

    admin_token, admin_user = register_and_login(client, email="uexp_admin@spendwise.test")
    with client.application.app_context():
        u = db.session.get(User, admin_user["id"])
        u.role = "admin"
        db.session.commit()

    res = client.get("/api/admin/users/export", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert "text/csv" in res.content_type
    text = res.data.decode("utf-8")
    assert "id,full_name,email,role,status,currency,date_format,created_at" in text
    assert "password_hash" not in text
    assert "uexp_admin@spendwise.test" in text
