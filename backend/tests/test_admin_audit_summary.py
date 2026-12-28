from extensions import db
from models.user import User
from tests.conftest import auth_headers, register_and_login


def test_admin_audit_summary_rbac_and_counts(client):
    u_tok, _ = register_and_login(client, email="asum_user@spendwise.test")
    assert client.get("/api/admin/audit-summary", headers=auth_headers(u_tok)).status_code == 403

    a_tok, a_user = register_and_login(client, email="asum_admin@spendwise.test")
    with client.application.app_context():
        u = db.session.get(User, a_user["id"])
        u.role = "admin"
        db.session.commit()

    res = client.get("/api/admin/audit-summary?days=30", headers=auth_headers(a_tok))
    assert res.status_code == 200
    data = res.get_json()
    assert data["window_days"] == 30
    assert "total_events" in data
    assert isinstance(data["by_action"], dict)
