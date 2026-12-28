from extensions import db
from models.user import User
from tests.conftest import auth_headers, register_and_login


def test_admin_platform_metrics_rbac_and_counts(client):
    u_tok, _ = register_and_login(client, email="amet_user@spendwise.test")
    assert client.get("/api/admin/metrics", headers=auth_headers(u_tok)).status_code == 403

    a_tok, a_user = register_and_login(client, email="amet_admin@spendwise.test")
    with client.application.app_context():
        u = db.session.get(User, a_user["id"])
        u.role = "admin"
        db.session.commit()

    res = client.get("/api/admin/metrics", headers=auth_headers(a_tok))
    assert res.status_code == 200
    data = res.get_json()
    assert data["users"] >= 2
    assert data["active_sessions"] >= 2
    for key in ("transactions", "budgets", "savings_goals", "recurring_payments", "loans", "investment_holdings", "notifications", "audit_logs"):
        assert key in data
