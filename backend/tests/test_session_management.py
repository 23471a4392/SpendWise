from tests.conftest import auth_headers, register_and_login


def test_active_sessions_and_revoke_others(client):
    token1, user = register_and_login(client, email="sessmgr@spendwise.test")
    login2 = client.post(
        "/api/auth/login",
        json={"email": user["email"], "password": "Password123"},
    )
    assert login2.status_code == 200
    token2 = login2.get_json()["token"]

    ls = client.get("/api/settings/sessions", headers=auth_headers(token2))
    assert ls.status_code == 200
    assert ls.get_json()["active_count"] == 2
    assert any(s["is_current"] for s in ls.get_json()["sessions"])

    rev = client.post("/api/settings/sessions/revoke-others", headers=auth_headers(token2))
    assert rev.status_code == 200
    assert rev.get_json()["revoked_count"] == 1

    # First session is revoked; second remains active
    assert client.get("/api/auth/me", headers=auth_headers(token1)).status_code == 401
    assert client.get("/api/auth/me", headers=auth_headers(token2)).status_code == 200
