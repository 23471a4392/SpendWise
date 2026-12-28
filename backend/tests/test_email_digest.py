from tests.conftest import auth_headers, register_and_login


def test_email_notification_digest_preview(client):
    token, user = register_and_login(client, email="digest@spendwise.test")
    headers = auth_headers(token)

    res = client.post("/api/notifications/send-digest", headers=headers, json={})
    assert res.status_code == 200
    digest = res.get_json()["digest"]
    assert digest["to"] == user["email"]
    assert digest["delivery_mode"] == "preview"
    assert digest["sent"] is False
    assert "SpendWise Digest" in digest["subject"]
    assert "text_body" in digest and "html_body" in digest
